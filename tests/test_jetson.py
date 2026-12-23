"""Portable inference selection and bounded diagnostic tests (no Jetson required)."""
import sys
import time
from types import SimpleNamespace

import numpy as np
import pytest

from classguard.transcriber import Transcriber
from classguard.wire import packet, parse, PREFIX
from deploy import edge_preflight


def fake_runtime(monkeypatch, *, count=1, supported=("int8_float16",), fail=False):
    calls = []

    class Model:
        def __init__(self, name, **kwargs):
            self.device = kwargs["device"]
            calls.append((name, kwargs))

        def transcribe(self, audio, **kwargs):
            assert audio.dtype == np.float32
            if fail and self.device == "cuda":
                raise RuntimeError("missing CUDA convolution runtime")
            return iter(()), None

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=Model))
    monkeypatch.setitem(sys.modules, "ctranslate2", SimpleNamespace(
        get_cuda_device_count=lambda: count,
        get_supported_compute_types=lambda device: set(supported)))
    return calls


def test_cpu_does_not_probe_cuda(monkeypatch):
    calls = fake_runtime(monkeypatch, count=0)
    model = Transcriber("local", device="cpu")
    assert model.backend == "cpu"
    assert calls[0][1]["compute_type"] == "int8"
    assert calls[0][1]["local_files_only"] is True


@pytest.mark.parametrize("count,supported,fail", [(0, (), False), (1, (), False), (1, ("float16",), True)])
def test_auto_falls_back_without_claiming_cuda(monkeypatch, count, supported, fail):
    calls = fake_runtime(monkeypatch, count=count, supported=supported, fail=fail)
    model = Transcriber("local", device="auto")
    assert model.backend == "cpu"
    assert calls[-1][1]["compute_type"] == "int8"


def test_cuda_requires_working_inference(monkeypatch):
    calls = fake_runtime(monkeypatch, fail=True)
    with pytest.raises(RuntimeError, match="Requested CUDA"):
        Transcriber("local", device="cuda")
    assert len(calls) == 1


@pytest.mark.parametrize("device", ["cuda", "auto"])
def test_cuda_reports_only_after_synthetic_inference(monkeypatch, device):
    calls = fake_runtime(monkeypatch)
    model = Transcriber("local", device=device)
    assert model.backend == "cuda"
    assert calls[0][1]["compute_type"] == "int8_float16"


def test_invalid_backend(monkeypatch):
    fake_runtime(monkeypatch)
    with pytest.raises(ValueError, match="ASR device"):
        Transcriber("local", device="tensorrt")


def test_hardware_detection_does_not_equate_arm_with_jetson(monkeypatch):
    monkeypatch.setattr(edge_preflight.platform, "machine", lambda: "aarch64")
    monkeypatch.setattr(edge_preflight, "read_text", lambda path: None)
    assert edge_preflight.hardware_info()["profile"] == "generic"
    monkeypatch.setattr(edge_preflight, "read_text", lambda path: "NVIDIA Jetson Orin Nano")
    assert edge_preflight.hardware_info()["profile"] == "jetson"


@pytest.mark.parametrize("semantic,backend,valid", [(True,"cuda",True),(True,"cpu",True),
    (True,None,True),(False,"off",True),(False,"cuda",False),(True,"off",False),(True,"unknown",False)])
def test_backend_heartbeat(semantic, backend, valid):
    now = time.time()
    data = packet("heartbeat", "1"*32, now, profile="balanced", semantic=semantic,
                  dropped=0, gaps=0, speech_skipped=0, speech_errors=0, speech_checked=0,
                  asr_backend=backend)
    if valid:
        assert parse(PREFIX+"heartbeat", data, now)[0]["asr_backend"] == backend
    else:
        with pytest.raises(ValueError, match="ASR backend"):
            parse(PREFIX+"heartbeat", data, now)


def test_microphone_rejects_incompatible_format_before_capture(monkeypatch):
    import threading
    from classguard.listener import microphone

    def unsupported(**kwargs):
        assert kwargs == dict(device=7, samplerate=16000, channels=1, dtype="int16")
        raise ValueError("unsupported format")

    monkeypatch.setitem(sys.modules, "sounddevice", SimpleNamespace(
        check_input_settings=unsupported, PortAudioError=RuntimeError))
    with pytest.raises(RuntimeError, match="mono 16 kHz PCM16"):
        next(microphone(7, threading.Event()))


def ready_backend_factory():
    def run():
        return "ok"
    run.backend = "cpu"
    return run


def test_worker_backend_cleared_and_recovered():
    from classguard.inference import IsolatedInference
    worker = IsolatedInference(ready_backend_factory)
    try:
        worker.warm()
        assert worker.backend == "cpu"
        worker.process.terminate()
        worker.process.join(timeout=5)
        assert worker.backend is None
        assert worker() == "ok"
        assert worker.backend == "cpu"
    finally:
        worker.close()
    assert worker.backend is None


def test_provision_digest_same_as_sha256(tmp_path):
    import hashlib
    from deploy.provision_asr import digest

    payload = b"synthetic model bytes" * 100000
    path = tmp_path / "sample"
    path.write_bytes(payload)
    assert digest(path) == hashlib.sha256(payload).hexdigest()
