"""Local, synthetic-only edge compatibility check; no broker or microphone capture."""
import argparse
import importlib.metadata
import json
import os
import platform
from pathlib import Path

from classguard.transcriber import DEVICES, require_model_directory, validate_device


def read_text(path):
    try:
        return Path(path).read_text(errors="replace").strip("\0\n ")
    except OSError:
        return None


def hardware_info():
    model = read_text("/proc/device-tree/model")
    l4t = read_text("/etc/nv_tegra_release")
    return {
        "architecture": platform.machine(),
        "os": platform.platform(),
        "python": platform.python_version(),
        "device_model": model,
        "l4t_release": l4t,
        "profile": "jetson" if l4t or (model and "jetson" in model.lower()) else "generic",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mic", help="Check input format only (no capture)")
    p.add_argument("--semantic-model", default=os.getenv("CG_EDGE_ASR") or None)
    p.add_argument("--semantic-device", choices=DEVICES, default=os.getenv("CG_EDGE_ASR_DEVICE", "cpu"))
    p.add_argument("--semantic-threads", type=int, choices=(1, 2, 3, 4),
                   default=int(os.getenv("CG_EDGE_ASR_THREADS", "2")))
    args = p.parse_args()
    validate_device(args.semantic_device)
    info = hardware_info()
    print(json.dumps(info, indent=2), flush=True)
    try:
        import numpy as np
        from classguard.edge import Screen
        from classguard.listener import RATE, HOP
        screen = Screen(profile="balanced")
        # Invoke both real bundled CPU models; no captured audio or network.
        if not np.isfinite(screen.vad.probability(np.zeros(HOP, dtype=np.float32))):
            raise RuntimeError("Silero returned a non-finite score")
        if not np.isfinite(screen.yam.scores(np.zeros(2 * HOP, dtype=np.float32))).all():
            raise RuntimeError("YAMNet returned non-finite scores")
        print("Acoustic inference: CPU ONNX Runtime + LiteRT synthetic check passed")
        for name in ("numpy", "onnxruntime", "ai-edge-litert", "sounddevice", "paho-mqtt"):
            print(f"{name}={importlib.metadata.version(name)}")
        if args.mic is not None:
            import sounddevice as sd
            mic = int(args.mic) if args.mic.isdecimal() else args.mic
            sd.check_input_settings(device=mic, samplerate=RATE, channels=1, dtype="int16")
            print("Microphone format supported; physical capture NOT tested")
        else:
            print("Microphone format/capture: not tested")
        if args.semantic_model:
            from classguard.transcriber import Transcriber
            model = Transcriber(require_model_directory(args.semantic_model),
                                threads=args.semantic_threads, device=args.semantic_device)
            model.transcribe(np.zeros(RATE, dtype=np.float32))
            print(f"ASR synthetic check passed: backend={model.backend} compute_type={model.compute_type}")
        else:
            print("ASR: disabled (no model requested)")
    except Exception as exc:
        p.exit(1, f"Edge preflight failed ({type(exc).__name__}): {exc}\n"
                  "Check the documented OS, Python, model and audio dependencies.\n")


if __name__ == "__main__":
    main()
