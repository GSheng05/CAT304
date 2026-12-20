"""Connects listening, transcription, notes and storage."""
from collections import deque
import io
import logging
import queue
import threading
import time
import wave

from .listener import RATE
from .notes import assess

LOG = logging.getLogger("classguard")


def to_wav(pcm):
    output = io.BytesIO()
    with wave.open(output, "wb") as target:
        target.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        target.writeframes(pcm)
    return output.getvalue()


class Engine:
    """Two threads: one never stops listening, the other does the slow AI work."""

    def __init__(self, listener, transcriber, model, store, publish, settings, show_transcripts=False):
        self.listener, self.transcriber, self.model = listener, transcriber, model
        self.store, self.publish, self.settings = store, publish, settings
        self.show_transcripts = show_transcripts
        self.moments = queue.Queue(maxsize=6)
        self.earlier = deque(maxlen=4)  # recent speech, in memory only
        self.stop = threading.Event()
        self.status = {"listening": False, "ai": None, "missed": 0, "checked": 0, "error": None}

    def listen(self, source):
        try:
            for block in source:
                if block is None:
                    self.listener.reset()
                    LOG.warning("Audio was lost; starting a fresh buffer")
                    continue
                self.status["listening"] = True
                level, moment = self.listener.feed(block, time.time())
                if moment is not None:
                    self._queue(moment)
                self.publish({"type": "level", **level, "status": dict(self.status)})
        except Exception as exc:
            LOG.exception("Listening stopped")
            self.status["error"] = f"Listening stopped: {exc}"
        finally:
            self.status["listening"] = False
            self.publish({"type": "status", "status": dict(self.status)})

    def _queue(self, moment):
        # If the AI falls behind, drop the oldest waiting moment and say so.
        while True:
            try:
                return self.moments.put_nowait(moment)
            except queue.Full:
                try:
                    self.moments.get_nowait()
                    self.moments.task_done()
                    self.status["missed"] += 1
                except queue.Empty:
                    pass

    def analyse(self, moment):
        transcript = ""
        if moment.speech >= self.listener.speech_threshold and self.transcriber is not None:
            transcript = self.transcriber.transcribe(moment.audio)
        recent = [text for at, text in self.earlier if moment.started_at - at < 60]
        note, ai_ok = assess(transcript, moment.sounds, moment.loudness_dbfs, recent, self.model)
        if ai_ok is not None:
            self.status["ai"] = ai_ok
        self.status["checked"] += 1
        if transcript:
            self.earlier.append((moment.ended_at, transcript))
        if self.show_transcripts:
            self.publish({"type": "heard", "transcript": transcript, "sounds": moment.sounds,
                          "at": moment.ended_at, "noted": note is not None})
        if note is None:
            return None
        note.update(transcript=transcript, sounds=moment.sounds, loudness=moment.loudness_dbfs,
                    delay=round(time.time() - moment.ended_at, 1))
        saved = self.store.add(note, moment.started_at, moment.device, to_wav(moment.context_pcm), self.settings)
        self.publish({"type": "note", "note": saved})
        return saved

    def work(self):
        if self.model is not None:
            try:
                self.model.warm_up()
                self.status["ai"] = True
            except (OSError, ValueError, KeyError) as exc:
                self.status["ai"] = False
                LOG.warning("The AI model did not start (%s). Fixed rules still work.", exc)
            self.publish({"type": "status", "status": dict(self.status)})
        while not (self.stop.is_set() and self.moments.empty()):
            try:
                moment = self.moments.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self.analyse(moment)
            except Exception as exc:
                LOG.exception("Could not analyse a moment")
                self.status["error"] = f"A moment could not be analysed ({type(exc).__name__})"
            finally:
                del moment
                self.moments.task_done()
