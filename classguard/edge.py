"""Pi or laptop. No database, transcription or dashboard dependencies."""

import argparse
import threading
import time
import wave
from collections import deque
from pathlib import Path
from uuid import uuid4

import numpy as np

from .listener import CONCERN, HOP, RATE, Silero, Yamnet, dbfs, microphone
from .wire import TTL, Link


def blocks(path, fast=False, on_frame=None):
    with wave.open(str(path), "rb") as wav:
        if wav.getparams()[:3] != (1, 2, RATE):
            raise ValueError("expected mono 16 kHz PCM16")
        while raw := wav.readframes(HOP):
            if on_frame:
                on_frame(time.time())
            if not fast:
                time.sleep(0.5)
            yield raw.ljust(2 * HOP, b"\0")


class Screen:
    """Accumulate maxima of overlapping YAMNet frames on the last five seconds."""

    def __init__(self, threshold=0.2, context=30, vad=None, yam=None):
        if not 0 < threshold <= 1 or not 30 <= context <= 60:
            raise ValueError("threshold (0,1], context 30..60 seconds")
        models = Path(__file__).resolve().parents[1] / "models"
        self.vad = vad or Silero(models / "silero_vad.onnx")
        self.yam = yam or Yamnet(models / "yamnet.tflite")
        self.indices = [self.yam.labels.index(s) for s in CONCERN]
        self.threshold = threshold
        self.ring = deque(maxlen=2 * context)
        self.window = deque(maxlen=10)
        self.reset()

    def reset(self):
        self.vad.reset()
        self.ring.clear()
        self.window.clear()
        self.previous = np.zeros(HOP, dtype=np.float32)
        self.cooldown = 0

    def feed(self, raw):
        if raw is None:
            self.reset()
            return
        start = time.perf_counter()
        if len(raw) != 2 * HOP:
            raise ValueError("half-second frames required")
        self.ring.append(raw)
        samples = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
        # Remove DC only on the analysis copy. Preserve the original for review.
        samples -= samples.mean()
        speech = float(self.vad.probability(samples))
        level = float(dbfs(samples))
        scores = np.zeros(len(CONCERN))
        if speech >= 0.5 or level >= -40:  # allow non-speech impacts through
            scores = self.yam.scores(np.concatenate((self.previous, samples)))[self.indices]
        self.previous = samples
        self.window.append((scores, speech, level))
        self.cooldown = max(0, self.cooldown - 1)
        if self.cooldown or max(scores) < self.threshold:
            return
        peaks = np.max([x[0] for x in self.window], axis=0)
        self.cooldown = 10
        features = dict(
            context_blocks=len(self.ring),
            sounds={s: float(p) for s, p in zip(CONCERN, peaks) if p >= min(0.02, self.threshold)},
            speech=max(x[1] for x in self.window),
            db=max(x[2] for x in self.window),
            screen_ms=1000 * (time.perf_counter() - start),
        )
        self.window.clear()
        return features, b"".join(self.ring)


class Outbox:
    """Hold at most four snapshots until a correlated server response or timeout."""

    def __init__(self):
        self.lock = threading.Lock()
        self.pending = {}
        self.dropped = 0

    def offer(self, features, context):
        with self.lock:
            if len(self.pending) >= 4:
                self.dropped += 1
                return
            self.pending[uuid4().hex] = [time.time(), features, context, 0, False]

    def receive(self, h, pcm):
        with self.lock:
            item = self.pending.get(h["event"])
            if not item or item[0] != h["at"]:
                return
            if h["kind"] == "done":
                del self.pending[h["event"]]
            elif h["kind"] == "request" and not item[4]:
                item[3:] = [0, True]

    def tick(self, link):
        with self.lock:
            now = time.time()
            for event, (at, features, ctx, last, asked) in list(self.pending.items()):
                if now - at >= TTL:
                    self.dropped += 1
                    del self.pending[event]
                elif now - last >= 2:
                    # Retry candidate too, in case server restarted after requesting evidence.
                    if not asked or last:
                        link.send("candidate", event, at, ctx[-20 * RATE :], **features)
                    if asked:
                        link.send("evidence", event, at, ctx)
                    self.pending[event][3] = now
            return len(self.pending)


def main():
    p = argparse.ArgumentParser()
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--wav", type=Path)
    source.add_argument("--mic", help="input index or name")
    p.add_argument("--fast", action="store_true", help="accelerate WAV only")
    p.add_argument("--threshold", type=float, default=0.2)
    p.add_argument("--context", type=int, default=30)
    p.add_argument("--time-frame", action="store_true", help="print WAV trigger block start time")
    args = p.parse_args()
    screen, out = Screen(args.threshold, args.context), Outbox()
    stop = threading.Event()
    link = Link("edge", out.receive)

    def maintain():
        beat = 0
        while not stop.wait(0.05):
            if time.time() - beat > 3 and link.ready.is_set():
                beat = time.time()
                link.send("heartbeat", uuid4().hex, beat)
            out.tick(link)

    worker = threading.Thread(target=maintain, daemon=True)
    worker.start()
    count = 0
    try:
        if args.wav:
            if not link.ready.wait(10):
                raise SystemExit("MQTT unavailable")
            starts = deque(maxlen=1)
            stream = blocks(args.wav, args.fast, starts.append)
        else:
            stream = microphone(int(args.mic) if args.mic.isdigit() else args.mic, stop)
        for raw in stream:
            result = screen.feed(raw)
            if result:
                if args.wav and args.time_frame:
                    print(f"frame_start={starts[0]}", flush=True)
                count += 1
                out.offer(*result)
                del result
        if args.wav:
            while out.tick(link):
                time.sleep(0.05)
            print(f"candidates={count} dropped={out.dropped}", flush=True)
            if out.dropped:
                raise SystemExit(2)
    finally:
        stop.set()
        worker.join()
        link.close()


if __name__ == "__main__":
    main()
