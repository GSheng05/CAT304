"""Local speech-to-text with faster-whisper. Audio stays in memory."""

import logging

logger = logging.getLogger(__name__)
DEVICES = ("cpu", "auto", "cuda")


def cuda_compute_type(runtime):
    """Probe the actual CTranslate2 runtime, not nvidia-smi or a GPU label."""
    if runtime.get_cuda_device_count() < 1:
        raise RuntimeError("CTranslate2 reports no CUDA device")
    supported = runtime.get_supported_compute_types("cuda")
    for kind in ("int8_float16", "float16"):
        if kind in supported:
            return kind
    raise RuntimeError("No supported CUDA ASR compute type")


def validate_device(device):
    if device not in DEVICES:
        raise ValueError("ASR device must be cpu, auto or cuda")
    return device



def require_model_directory(model):
    """Validate the pinned, fully local operational model layout before startup."""
    from pathlib import Path
    if not model:
        raise ValueError("Set a pre-provisioned local Whisper model directory")
    root = Path(model)
    required = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
    missing = [name for name in required if not (root/name).is_file()]
    if missing:
        raise ValueError("Local Whisper directory missing: " + ", ".join(missing))
    return str(root.resolve())


class Transcriber:
    def __init__(self, model="small", languages=("en",), threads=4, download=False, device="cpu"):
        validate_device(device)
        from faster_whisper import WhisperModel
        self.languages = tuple(languages)

        def load(backend, compute):
            return WhisperModel(model, device=backend, compute_type=compute,
                                cpu_threads=threads, local_files_only=not download)

        if device != "cpu":
            try:
                import ctranslate2
                import numpy as np
                compute = cuda_compute_type(ctranslate2)
                self.model = load("cuda", compute)
                # Loading alone can succeed with missing convolution libraries.
                # Force real inference on generated silence, never captured speech.
                self.transcribe(np.zeros(16000, dtype=np.float32))
                self.backend = "cuda"
                self.compute_type = compute
            except Exception as exc:
                # No model path, raw audio or transcript in the diagnostic.
                logger.warning("ASR CUDA initialization/inference failed (%s)", type(exc).__name__)
                if hasattr(self, "model"):
                    del self.model
                if device == "cuda":
                    raise RuntimeError("Requested CUDA ASR unavailable; check runtime or select cpu") from None
                logger.warning("ASR auto: falling back to CPU int8")
                self.backend = "cpu"
                self.compute_type = "int8"
                self.model = load(self.backend, self.compute_type)
        else:
            self.backend = "cpu"
            self.compute_type = "int8"
            self.model = load(self.backend, self.compute_type)
        # Child workers do not necessarily inherit the parent's log configuration.
        logger.warning("ASR backend=%s compute_type=%s requested=%s",
                       self.backend, self.compute_type, device)

    def _language(self, audio):
        if len(self.languages) == 1:
            return self.languages[0]
        # Pick among the classroom's languages only; short clips are often
        # mistaken for unrelated ones. Spoken Malay is often heard as Indonesian.
        _, _, ranked = self.model.detect_language(audio)
        scores = dict(ranked)
        if "ms" in self.languages:
            scores["ms"] = scores.get("ms", 0) + scores.get("id", 0)
        return max(self.languages, key=lambda code: scores.get(code, 0))

    def transcribe(self, audio):
        segments, _ = self.model.transcribe(
            audio, language=self._language(audio), beam_size=1, temperature=0.0,
            condition_on_previous_text=False, without_timestamps=True)
        # Whisper invents text for noise. Drop segments it doubts itself.
        return " ".join(s.text.strip() for s in segments
                        if not (s.no_speech_prob > 0.6 and s.avg_logprob < -0.7)
                        and s.avg_logprob > -1.2 and s.compression_ratio < 2.4).strip()
