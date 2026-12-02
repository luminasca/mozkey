
import argparse
import bz2
import os
import re
import shutil
import tempfile
import urllib.request
from pathlib import Path

from pin_dictionary_inputs import read_lock, verify


ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).parent / "locks/daily_sources.json"

OUT_DIR = (
    ROOT / "src/data/dictionary_koyasi/generated/personal_names"
)

BZ2 = OUT_DIR / "mozcdic-ut-personal-names.txt.bz2"
TXT = OUT_DIR / "mozcdic-ut-personal-names.txt"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    spec = read_lock(LOCK)["personal_names"]

    repository = spec["repository"]
    revision = spec["revision"]

    if repository != "utuhiro78/mozcdic-ut-personal-names":
        raise ValueError("Unexpected repository")

    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Invalid revision")

    url = (
        f"https://raw.githubusercontent.com/"
        f"{repository}/{revision}/{spec['path']}"
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if not args.skip_download:
        print(f"Downloading: {url}")

        with tempfile.NamedTemporaryFile(
            dir=OUT_DIR, suffix=".tmp", delete=False
        ) as file:
            tmp = Path(file.name)

        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozkey-dictionary/1.0"},
            )

            total = 0

            with urllib.request.urlopen(
                request, timeout=60
            ) as response, tmp.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)

                    if total > spec["bytes"]:
                        raise ValueError("Unexpected download size")

                    output.write(chunk)

            if not verify(tmp, spec):
                raise ValueError("SHA256 or byte count mismatch")

            os.replace(tmp, BZ2)

        finally:
            tmp.unlink(missing_ok=True)

    if not verify(BZ2, spec):
        raise ValueError("Archive verification failed")

    print("Archive verification: PASS")
    print("Decompressing dictionary...")

    with tempfile.NamedTemporaryFile(
        dir=OUT_DIR, suffix=".tmp", delete=False
    ) as file:
        tmp = Path(file.name)

    try:
        with bz2.open(BZ2, "rb") as source:
            with tmp.open("wb") as output:
                shutil.copyfileobj(source, output)

        if tmp.stat().st_size == 0:
            raise ValueError("Empty dictionary")

        os.replace(tmp, TXT)

    finally:
        tmp.unlink(missing_ok=True)

    print(f"Archive: {BZ2}")
    print(f"Output: {TXT}")
    print(f"Bytes: {TXT.stat().st_size:,}")
    print("Personal names import: PASS")


if __name__ == "__main__":
    main()
