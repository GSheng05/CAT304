"""Provision public ASR artifacts only; run once while online, never during capture."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

FILES = {
    "small": {
        "config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
        "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
    },
    "tiny": {
        "config.json": "a73a28cdfe1c43ccc7202fa333d1f89c202477271407ae9a7f19afa52039cac8",
        "model.bin": "dcb76c6586fc06cbdac6dd21f14cfd129cc4cdd9dce19bf4ffa62e59cbe6e6d1",
    },
}
REVISIONS = {"small": "536b0662742c02347bc0e980a01041f333bce120",
             "tiny": "d90ca5fe260221311c53c58e660288d3deb8d356"}
SHARED = {"tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
          "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"}


def digest(path):
    # hashlib.file_digest was added in Python 3.11; JetPack 6 uses 3.10.
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1024 * 1024):
            hasher.update(block)
    return hasher.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=FILES)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    target = args.directory.resolve()
    project = Path(__file__).resolve().parents[1]
    if target == project or project in target.parents:
        p.error("Store model assets outside the project")
    target.mkdir(parents=True, exist_ok=True)
    for filename, sha in {**FILES[args.model], **SHARED}.items():
        dest = target / filename
        if dest.exists():
            if digest(dest) != sha:
                raise RuntimeError(f"Unexpected existing {filename}; do not overwrite it")
            continue
        temp = dest.with_suffix(dest.suffix + ".download")
        url = f"https://huggingface.co/Systran/faster-whisper-{args.model}/resolve/{REVISIONS[args.model]}/{filename}"
        try:
            with urlopen(url, timeout=120) as source, temp.open("xb") as output:
                while block := source.read(1024*1024):
                    output.write(block)
            if digest(temp) != sha:
                raise RuntimeError(f"Public asset hash changed: {filename}")
            temp.rename(dest)
        finally:
            temp.unlink(missing_ok=True)
        print(f"Verified {filename}")


if __name__ == "__main__":
    main()
