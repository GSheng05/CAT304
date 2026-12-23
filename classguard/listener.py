"""Microphone listening: rolling memory buffer, sound labels and speech detection.

This runs on the edge (Jetson or a development host). It needs only numpy,
onnxruntime, ai-edge-litert and sounddevice, and it never writes audio to disk.
"""
from collections import deque
from dataclasses import dataclass, field
import queue
import time
import wave
import zipfile

import numpy as np

RATE = 16_000
HOP = RATE // 2  # half-second blocks
BUFFER_BLOCKS = 120  # 60 seconds
CONTEXT_BLOCKS = 40  # up to 20 seconds kept with a flagged moment
QUIET_BLOCKS = 2  # one quiet second ends a moment
MAX_BLOCKS = 16  # eight seconds, so alerts are not held back by long speech

# Sounds worth mentioning to the AI even at low scores. Acted angry voices in
# CREMA-D only reached 0.02-0.04 on Screaming, far below a 0.5 trigger.
CONCERN = ("Screaming", "Shout", "Yell", "Bellow", "Children shouting", "Crying, sobbing",
           "Wail, moan", "Whimper", "Groan", "Slap, smack", "Smash, crash", "Shatter",
           "Breaking", "Thump, thud", "Bang", "Explosion", "Gunshot, gunfire", "Fire alarm",
           "Smoke detector, smoke alarm")
FAINT = 0.02
# Provisional: tune on your own staged recordings, then retest on fresh ones.
URGENT = {"Screaming": 0.3, "Gunshot, gunfire": 0.5, "Explosion": 0.5, "Fire alarm": 0.5,
          "Smoke detector, smoke alarm": 0.5}


@dataclass
class Moment:
    """One stretch of sound, passed from the listener to the analysis worker."""
    device: str
    started_at: float
    ended_at: float
    audio: np.ndarray  # float32 samples to transcribe
    context_pcm: bytes  # up to 20 s of PCM16 ending here, saved only if flagged
    sounds: dict = field(default_factory=dict)  # label -> peak score
    speech: float = 0.0
    loudness_dbfs: float = -96.0


class Silero:
    def __init__(self, path):
        import onnxruntime as ort
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
        self.reset()

    def reset(self):
        self.state = np.zeros((2, 1, 128), dtype=np.float32)
        self.context = np.zeros(64, dtype=np.float32)
        self.tail = np.empty(0, dtype=np.float32)

    def probability(self, samples):
        audio = np.concatenate((self.tail, samples))
        stop = len(audio) // 512 * 512
        peak = 0.0
        for start in range(0, stop, 512):
            chunk = audio[start:start + 512]
            output, self.state = self.model.run(None, {
                "input": np.concatenate((self.context, chunk))[None, :],
                "state": self.state, "sr": np.array(RATE, dtype=np.int64)})
            peak = max(peak, output.item())
            self.context = chunk[-64:].copy()
        self.tail = audio[stop:].copy()
        return peak


class Yamnet:
    def __init__(self, path):
        from ai_edge_litert.interpreter import Interpreter
        self.model = Interpreter(model_path=str(path), num_threads=2)
        self.model.allocate_tensors()
        self.source = self.model.get_input_details()[0]["index"]
        self.output = self.model.get_output_details()[0]["index"]
        with zipfile.ZipFile(path) as archive:
            self.labels = archive.read("yamnet_label_list.txt").decode("utf-8-sig").splitlines()

    def scores(self, frame):
        self.model.set_tensor(self.source, frame[-15600:].astype(np.float32))
        self.model.invoke()
        return self.model.get_tensor(self.output)[0].copy()


def dbfs(samples):
    rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0
    return 20 * np.log10(max(rms, 1e-5))


class Listener:
    """Turns half-second PCM16 blocks into labelled moments."""

    def __init__(self, vad, yamnet, device="laptop", loud_dbfs=-30.0, speech_threshold=0.5):
        self.vad, self.yamnet, self.device = vad, yamnet, device
        self.loud_dbfs, self.speech_threshold = loud_dbfs, speech_threshold
        self.concern = [yamnet.labels.index(name) for name in CONCERN]
        self.ring = deque(maxlen=BUFFER_BLOCKS)
        self.previous = np.zeros(HOP, dtype=np.float32)
        self._close()

    def _close(self):
        self.open, self.quiet, self.urgent_at = [], 0, None
        self.peak, self.speech, self.loudest = None, 0.0, -96.0

    def reset(self):
        """Forget everything after a capture gap, so clips never join unrelated audio."""
        self.ring.clear()
        self.vad.reset()
        self.previous = np.zeros(HOP, dtype=np.float32)
        self._close()

    def feed(self, block, now):
        """Return (level, moment). moment is None until a stretch of sound ends."""
        samples = np.frombuffer(block, dtype="<i2").astype(np.float32) / 32768.0
        self.ring.append(block)
        speech = self.vad.probability(samples)
        scores = self.yamnet.scores(np.concatenate((self.previous, samples)))
        loudness = dbfs(samples)
        hint = float(scores[self.concern].max())
        active = speech >= self.speech_threshold or loudness >= self.loud_dbfs or hint >= 0.1
        level = {"loudness": round(loudness, 1), "speech": round(speech, 2),
                 "sounds": [self.yamnet.labels[i] for i in np.argsort(scores)[::-1][:3]
                            if scores[i] >= 0.15 and self.yamnet.labels[i] != "Silence"]}
        if active and not self.open:
            self.open = [self.previous]  # keep the start of the first word
        moment = None
        if self.open:
            self.open.append(samples)
            self.peak = scores if self.peak is None else np.maximum(self.peak, scores)
            self.speech = max(self.speech, speech)
            self.loudest = max(self.loudest, loudness)
            self.quiet = 0 if active else self.quiet + 1
            if self.urgent_at is None and any(
                    scores[self.yamnet.labels.index(name)] >= limit for name, limit in URGENT.items()):
                self.urgent_at = len(self.open)
            # A clear scream is passed on about a second later, not after eight.
            urgent = self.urgent_at is not None and len(self.open) >= self.urgent_at + 2
            if self.quiet >= QUIET_BLOCKS or len(self.open) > MAX_BLOCKS or urgent:
                moment = self._finish(now)
        self.previous = samples
        return level, moment

    def _finish(self, now):
        labels = self.yamnet.labels
        sounds = {labels[i]: round(float(self.peak[i]), 3) for i in np.argsort(self.peak)[::-1][:5]
                  if self.peak[i] >= 0.1 and labels[i] != "Silence"}
        for i in self.concern:
            if self.peak[i] >= FAINT:
                sounds[labels[i]] = round(float(self.peak[i]), 3)
        moment = Moment(device=self.device, started_at=now - len(self.open) * HOP / RATE, ended_at=now,
                        audio=np.concatenate(self.open),
                        context_pcm=b"".join(list(self.ring)[-CONTEXT_BLOCKS:]),
                        sounds=sounds, speech=self.speech, loudness_dbfs=round(self.loudest, 1))
        self._close()
        return moment


def microphone(device, stop):
    """Yield half-second PCM16 blocks, or None after lost audio."""
    import sounddevice as sd
    try:
        sd.check_input_settings(device=device, samplerate=RATE, channels=1, dtype="int16")
    except (ValueError, sd.PortAudioError) as exc:
        raise RuntimeError("Input cannot provide mono 16 kHz PCM16. Check microphone index, "
                           "PortAudio/ALSA permissions and OS resampling.") from exc
    blocks = queue.Queue(maxsize=20)

    def capture(data, frames, timing, status):
        try:
            blocks.put_nowait(None if status or frames != HOP else bytes(data))
        except queue.Full:
            pass  # the sequence gap is reported below

    with sd.RawInputStream(device=device, samplerate=RATE, channels=1, dtype="int16",
                           blocksize=HOP, callback=capture):
        while not stop.is_set():
            full = blocks.full()
            try:
                block = blocks.get(timeout=3)
            except queue.Empty:
                raise RuntimeError("The microphone stopped sending audio") from None
            if full:
                while not blocks.empty():
                    blocks.get_nowait()
                block = None
            yield block


def wav_file(path, stop, realtime=True):
    """Yield a mono 16 kHz PCM16 WAV like a microphone, followed by silence."""
    with wave.open(str(path), "rb") as source:
        if source.getparams()[:3] != (1, 2, RATE):
            raise ValueError(f"{path}: expected mono 16 kHz PCM16 WAV")
        pcm = source.readframes(source.getnframes())
    pcm += bytes(HOP * 2 * 4)
    for start in range(0, len(pcm) - HOP * 2 + 1, HOP * 2):
        if stop.is_set():
            return
        if realtime:
            time.sleep(HOP / RATE)
        yield pcm[start:start + HOP * 2]
