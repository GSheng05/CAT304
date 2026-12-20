"""Run ClassGuard Live: python -m classguard --help"""
import argparse
import logging
from pathlib import Path
import threading

from .listener import Listener, Silero, Yamnet, microphone, wav_file

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(prog="classguard", description="Classroom sound notes, fully on this computer.")
    parser.add_argument("--list-mics", action="store_true", help="Show microphones and exit")
    parser.add_argument("--check-mic", action="store_true", help="Show sound levels for 10 seconds; nothing is saved or transcribed")
    parser.add_argument("--mic", help="Microphone number or name (default: system microphone)")
    parser.add_argument("--wav", type=Path, help="Replay a mono 16 kHz WAV instead of using the microphone")
    parser.add_argument("--name", default="laptop", help="Device or classroom name shown on notes")
    parser.add_argument("--whisper", default="small", help="Speech model: tiny, base, small, medium or a folder")
    parser.add_argument("--languages", default="en", help="Comma-separated codes, such as en,ms,zh")
    parser.add_argument("--llm", default="qwen3:4b", help="Ollama model name, or 'none' for fixed rules only")
    parser.add_argument("--download", action="store_true", help="Allow the speech model to be downloaded once")
    parser.add_argument("--loud", type=float, default=-30, help="Level in dBFS that counts as loud")
    parser.add_argument("--show-transcripts", action="store_true",
                        help="Testing only: also show ordinary speech on the dashboard")
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--keep-days", type=int, default=30)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.keep_days < 1:
        parser.error("--keep-days must be at least 1")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("faster_whisper").setLevel(logging.WARNING)
    if args.list_mics:
        import sounddevice as sd
        for index, device in enumerate(sd.query_devices()):
            if device["max_input_channels"]:
                print(f"{'*' if index == sd.default.device[0] else ' '} {index:3} {device['name']}")
        return
    mic = int(args.mic) if args.mic and args.mic.isdecimal() else args.mic
    stop = threading.Event()
    listener = Listener(Silero(ROOT / "models/silero_vad.onnx"), Yamnet(ROOT / "models/yamnet.tflite"),
                        args.name, loud_dbfs=args.loud)
    if args.check_mic:
        for count, block in enumerate(microphone(mic, stop)):
            if block is not None:
                level, _ = listener.feed(block, 0)
                print(f"{level['loudness']:6.1f} dBFS  speech {level['speech']:.2f}  {', '.join(level['sounds'])}")
            if count >= 19:
                return

    import uvicorn
    from .engine import Engine
    from .notes import LocalModel
    from .server import Feed, create_app
    from .store import Store
    from .transcriber import Transcriber

    try:
        transcriber = Transcriber(args.whisper, args.languages.split(","), download=args.download)
    except Exception as exc:
        if args.download or type(exc).__name__ != "LocalEntryNotFoundError":
            raise
        parser.exit(1, f"The Whisper '{args.whisper}' model is not on this computer. Run once with --download.\n")
    store, feed = Store(args.data, args.keep_days), Feed()
    model = None if args.llm == "none" else LocalModel(args.llm)
    engine = Engine(listener, transcriber, model, store, feed.publish,
                    {"whisper": args.whisper, "languages": args.languages, "llm": args.llm, "loud": args.loud},
                    args.show_transcripts)
    source = wav_file(args.wav, stop) if args.wav else microphone(mic, stop)
    threads = [threading.Thread(target=engine.listen, args=(source,), daemon=True),
               threading.Thread(target=engine.work, daemon=True)]
    for thread in threads:
        thread.start()
    print(f"Dashboard: http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    try:
        uvicorn.run(create_app(store, feed, engine.status), host="127.0.0.1", port=args.port, log_level="warning")
    finally:
        stop.set()
        engine.stop.set()
        for thread in threads:
            thread.join(timeout=60)
        store.close()


if __name__ == "__main__":
    main()
