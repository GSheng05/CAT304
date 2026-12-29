"""Wireless microphone: a Raspberry Pi captures, the Jetson receives and does the rest.

On the Pi this one file is enough. It needs only Python 3.9+ and arecord:
    python3 node.py 10.0.0.5 --tls ~/classguard-node
On the Jetson, classguard.edge --mic node reads receive() like a local microphone.

Audio stays in memory on both devices. The link is TLS with a certificate on each side.
"""
import argparse
import ipaddress
import queue
import re
import socket
import ssl
import struct
import subprocess
import sys
import threading
import time
from array import array
from pathlib import Path

RATE = 16_000
BLOCK = RATE  # bytes in half a second of mono PCM16, the same as listener.HOP * 2
PORT = 8884
JETSON = "classguard-jetson"  # name in the certificate, so a changed IP address is fine
NODE = "classguard-node"
HELLO = b"CGN1"  # sent by the Jetson once it has accepted the Pi's certificate
FRAME = struct.Struct("!Q")  # block number, then BLOCK bytes. A jump means lost audio.
SILENT = 3  # seconds without a full block before the Jetson drops the connection


def context(purpose, folder, name):
    folder = Path(folder).expanduser()
    ctx = ssl.create_default_context(purpose, cafile=str(folder / "ca.crt"))
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_cert_chain(folder / (name + ".crt"), folder / (name + ".key"))
    return ctx


# --- Jetson -----------------------------------------------------------------

def exactly(conn, size, deadline):
    data = bytearray()
    while len(data) < size:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("no audio")
        conn.settimeout(left)
        part = conn.recv(size - len(data))
        if not part:
            raise ConnectionError("closed")
        data += part
    return bytes(data)


def receive(folder, stop, port=PORT, address="0.0.0.0", log=print):
    """Yield half-second PCM16 blocks, or None after lost audio. One Pi at a time.

    Yields nothing while no Pi is connected, so the dashboard reports no microphone.
    """
    ctx = context(ssl.Purpose.CLIENT_AUTH, folder, "jetson")
    with socket.socket() as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Small buffers: after a stall, old audio must not pile up and arrive late.
        server.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2 * BLOCK)
        server.bind((address, port))
        server.listen(2)
        server.settimeout(1)
        log(f"Waiting for the Raspberry Pi on port {server.getsockname()[1]}", flush=True)
        while not stop.is_set():
            try:
                raw, peer = server.accept()
            except TimeoutError:
                continue
            except socket.timeout:  # a separate class before Python 3.10
                continue
            started = False
            try:
                raw.settimeout(5)
                with ctx.wrap_socket(raw, server_side=True) as conn:
                    subject = dict(pair for part in conn.getpeercert()["subject"] for pair in part)
                    if subject.get("commonName") != NODE:
                        raise ssl.SSLError("not the Pi's certificate")
                    conn.sendall(HELLO)
                    log(f"Raspberry Pi connected from {peer[0]}", flush=True)
                    expected = None
                    while not stop.is_set():
                        frame = exactly(conn, FRAME.size + BLOCK, time.monotonic() + SILENT)
                        number = FRAME.unpack_from(frame)[0]
                        if expected is not None and number != expected:
                            yield None
                        expected = number + 1
                        started = True
                        yield frame[FRAME.size:]
            except OSError as exc:  # includes TLS errors and timeouts
                log(f"Raspberry Pi {'disconnected' if started else 'refused'}: "
                    f"{exc or type(exc).__name__}", flush=True)
            finally:
                raw.close()
            if started and not stop.is_set():
                yield None


# --- Raspberry Pi -----------------------------------------------------------

def private(address):
    ip = ipaddress.ip_address(address)
    if not (ip.is_loopback or any(ip in ipaddress.ip_network(n) for n in
                                  ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))):
        raise ValueError("Use the Jetson's private network address")
    return str(ip)


def find_microphone(listing):
    """First USB recording device in `arecord -l`, else the first of any kind."""
    found = re.findall(r"^card \d+: (\S+) \[(.*?)\], device (\d+): (.*)$", listing, re.M)
    if not found:
        raise RuntimeError("No microphone found. Plug the webcam in and run: arecord -l")
    card, _, device, _ = next((m for m in found if "usb" in " ".join(m).lower()), found[0])
    return f"plughw:CARD={card},DEV={device}"  # plughw converts to mono 16 kHz


def arecord(device):
    if not device:
        listing = subprocess.run(["arecord", "-l"], stdout=subprocess.PIPE, text=True).stdout
        device = find_microphone(listing)
    return device, ["arecord", "-D", device, "-t", "raw", "-f", "S16_LE", "-r", str(RATE), "-c", "1"]


def level(pcm):
    """Loudest sample, 0 to 100 percent."""
    samples = array("h", pcm)
    if sys.byteorder == "big":
        samples.byteswap()
    return max(max(samples), -min(samples)) * 100 // 32768


class Capture(threading.Thread):
    """Number every block. When the network is slow, drop the oldest blocks."""

    def __init__(self, command):
        super().__init__(daemon=True)
        self.command = command  # function returning (name, arguments)
        self.blocks = queue.Queue(maxsize=6)  # three seconds
        self.number = 0

    def put(self, pcm):
        while True:
            try:
                self.blocks.put_nowait((self.number, pcm))
                break
            except queue.Full:
                try:
                    self.blocks.get_nowait()
                except queue.Empty:
                    pass
        self.number += 1

    def clear(self):
        while True:
            try:
                self.blocks.get_nowait()
            except queue.Empty:
                return

    def errors(self, stream):
        for line in stream:
            text = line.decode(errors="replace").strip()
            if "overrun" in text:
                self.number += 1  # audio was lost, so leave a hole for the Jetson to see
            elif text and not text.startswith("Recording"):
                print("Microphone:", text, flush=True)

    def run(self):
        while True:
            try:
                name, command = self.command()
                print("Microphone:", name, flush=True)
                process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                threading.Thread(target=self.errors, args=(process.stderr,), daemon=True).start()
                while len(pcm := process.stdout.read(BLOCK)) == BLOCK:
                    self.put(pcm)
                process.wait()
            except (OSError, RuntimeError) as exc:
                print("Microphone:", exc, flush=True)
            self.number += 1
            print("Microphone stopped. Trying again in 3 seconds.", flush=True)
            time.sleep(3)


def send(address, port, ctx, capture):
    """Stream until the connection fails."""
    with socket.socket() as raw:
        raw.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, BLOCK)
        raw.settimeout(5)
        raw.connect((address, port))
        with ctx.wrap_socket(raw, server_hostname=JETSON) as conn:
            if exactly(conn, len(HELLO), time.monotonic() + 10) != HELLO:
                raise ConnectionError("not a ClassGuard Jetson")
            conn.settimeout(5)
            print("Connected. Sending sound to the Jetson.", flush=True)
            capture.clear()  # only live sound, nothing from before the connection
            sent = peak = 0
            while True:
                number, pcm = capture.blocks.get()
                conn.sendall(FRAME.pack(number) + pcm)
                sent, peak = sent + 1, max(peak, level(pcm))
                if sent % 20 == 0:
                    print(f"Sending. Loudest in the last 10 seconds: {peak}%", flush=True)
                    peak = 0


def main():
    p = argparse.ArgumentParser(description="Send this device's microphone to the Jetson")
    p.add_argument("jetson", nargs="?", help="Jetson's IP address")
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--tls", default="~/classguard-node", help="folder with ca.crt, node.crt, node.key")
    p.add_argument("--device", help="arecord device (default: first USB microphone)")
    p.add_argument("--check", action="store_true", help="show the microphone level for 5 seconds, send nothing")
    args = p.parse_args()
    if not args.check and not args.jetson:
        p.error("give the Jetson's IP address, or --check")
    if args.check:
        capture = Capture(lambda: arecord(args.device))
        capture.start()
        print("Speak now.", flush=True)
        for _ in range(10):
            try:
                print(f"{level(capture.blocks.get(timeout=5)[1]):3d}%", flush=True)
            except queue.Empty:
                raise SystemExit("No sound received from the microphone")
        return
    try:
        address = private(args.jetson)
        ctx = context(ssl.Purpose.SERVER_AUTH, args.tls, "node")
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    capture = Capture(lambda: arecord(args.device))
    capture.start()
    while True:
        try:
            send(address, args.port, ctx, capture)
        except OSError as exc:
            print(f"Not connected to the Jetson: {exc or type(exc).__name__}. Trying again.", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
