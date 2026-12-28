"""Raspberry Pi to Jetson audio link, over real TLS sockets on this computer."""
import queue
import shutil
import socket
import ssl
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from classguard import node
from classguard.listener import HOP

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("openssl") or not shutil.which("sh"),
                                reason="needs openssl and sh")


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    def make(name):
        folder = tmp_path_factory.mktemp("tls") / name
        subprocess.run(["sh", (ROOT / "deploy/node-certs.sh").as_posix(), folder.as_posix(), "2"], check=True)
        return folder
    return make("good"), make("other")


def block(value):
    return bytes([value, 0]) * HOP


class Jetson:
    def __init__(self, folder):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.stop, self.got, self.log = threading.Event(), queue.Queue(), []
        self.thread = threading.Thread(target=self.run, args=(folder,), daemon=True)
        self.thread.start()
        self.wait("Waiting")

    def run(self, folder):
        for item in node.receive(folder, self.stop, self.port, "127.0.0.1",
                                 log=lambda text, flush: self.log.append(text)):
            self.got.put(item)

    def wait(self, text):
        end = time.monotonic() + 10
        while not any(text in line for line in self.log):
            assert time.monotonic() < end, self.log
            time.sleep(.01)

    def next(self):
        return self.got.get(timeout=10)


@pytest.fixture
def jetson(certs):
    j = Jetson(certs[0] / "jetson")
    yield j
    j.stop.set()
    j.thread.join(5)
    assert not j.thread.is_alive()


def pi(jetson, folder, capture):
    """Run the real sender in a thread. The returned list gets its final error."""
    ended = []

    def run():
        try:
            node.send("127.0.0.1", jetson.port,
                      node.context(ssl.Purpose.SERVER_AUTH, folder, "node"), capture)
        except OSError as exc:
            ended.append(exc)
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, ended


def fake_capture():
    return SimpleNamespace(blocks=queue.Queue(), clear=lambda: None)


def test_block_size_matches_the_detector():
    assert node.BLOCK == 2 * HOP


def test_audio_arrives_unchanged_and_a_missing_block_is_a_gap(jetson, certs):
    capture = fake_capture()
    pi(jetson, certs[0] / "pi", capture)
    for number in (7, 8, 10):  # 9 was lost
        capture.blocks.put((number, block(number)))
    assert [jetson.next() for _ in range(4)] == [block(7), block(8), None, block(10)]


def test_silent_pi_is_dropped_and_can_come_back(jetson, certs):
    first = fake_capture()
    pi(jetson, certs[0] / "pi", first)
    first.blocks.put((0, block(1)))
    assert jetson.next() == block(1)
    start = time.monotonic()
    assert jetson.next() is None  # powered off: no close message arrives
    assert 2 < time.monotonic() - start < 5
    second = fake_capture()
    pi(jetson, certs[0] / "pi", second)
    second.blocks.put((0, block(2)))
    assert jetson.next() == block(2)


def test_other_certificates_are_refused(jetson, certs, tmp_path):
    thread, ended = pi(jetson, certs[1] / "pi", fake_capture())
    thread.join(15)
    assert ended
    # Signed by the right authority but not the Pi's identity.
    for name, source in (("ca.crt", "ca.crt"), ("node.crt", "jetson.crt"), ("node.key", "jetson.key")):
        shutil.copy(certs[0] / "jetson" / source, tmp_path / name)
    thread, ended = pi(jetson, tmp_path, fake_capture())
    thread.join(15)
    assert ended
    # No TLS at all.
    with socket.create_connection(("127.0.0.1", jetson.port)) as s:
        s.sendall(b"GET / HTTP/1.0\r\n\r\n")
    # A real Pi still works afterwards, and nothing from the others came through.
    capture = fake_capture()
    pi(jetson, certs[0] / "pi", capture)
    capture.blocks.put((0, block(3)))
    assert jetson.next() == block(3)


def test_slow_network_drops_oldest_blocks():
    capture = node.Capture(None)
    for value in range(10):
        capture.put(block(value))
    assert [capture.blocks.get_nowait()[0] for _ in range(6)] == [4, 5, 6, 7, 8, 9]


def test_finds_the_webcam_before_other_cards():
    listing = ("**** List of CAPTURE Hardware Devices ****\n"
               "card 0: Other [Other], device 0: Something [Something]\n  Subdevices: 1/1\n"
               "card 2: C920 [HD Pro Webcam C920], device 0: USB Audio [USB Audio]\n")
    assert node.find_microphone(listing) == "plughw:CARD=C920,DEV=0"
    with pytest.raises(RuntimeError, match="No microphone"):
        node.find_microphone("")


def test_level_and_private_address():
    assert node.level(bytes(100)) == 0
    assert node.level(b"\x00\x80" * 10) == 100
    assert node.private("10.1.2.3") == "10.1.2.3"
    with pytest.raises(ValueError):
        node.private("8.8.8.8")
