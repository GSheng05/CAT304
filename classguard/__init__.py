"""ClassGuard Live: sound labels, transcription and local AI notes."""

# Opt out before any direct or transitive library import creates a runtime.
import os

os.environ["ORT_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["DO_NOT_TRACK"] = "1"
