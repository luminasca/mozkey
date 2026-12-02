
import argparse
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src/data/dictionary_koyasi"
BUILD = ROOT / "src/data/dictionary_oss/BUILD.bazel"

TARGETS = {
    "sample": "mozcdic_ut_sample",
    "daily": "mozcdic_ut_daily_local",
    "rich": "mozcdic_ut_rich_local",
    "max": "mozcdic_ut_max_local",
    "daily_core": "mozcdic_ut_daily_core_local",
}

REQUIRED_FILES = {
    "sample": [
        "sample/mozcdic-ut-sample.txt",
    ],
    "daily": [
        "generated/profiled/mozcdic-ut-daily.txt",
        "generated/profiled/dic-nico-pixiv-delta.txt",
        "generated/profiled/koyasi-syntax-guard.txt",
        "generated/profiled/mozcdic-ut-personal-names-daily.txt",
    ],
    "rich": [
        "generated/profiled/mozcdic-ut-rich.txt",
    ],
    "max": [
        "generated/profiled/mozcdic-ut-max.txt",
    ],
    "daily_core": [
        "generated/profiled/mozcdic-ut-daily.txt",
        "generated/profiled/koyasi-syntax-guard.txt",
        "generated/profiled/mozcdic-ut-personal-names-daily.txt",
    ],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile",
        choices=TARGETS,
        default="sample",
    )
    args = parser.parse_args()

    profile = args.profile

    for filename in REQUIRED_FILES[profile]:
        path = DATA / filename
        if not path.is_file():
            raise SystemExit(f"Missing dictionary: {path}")

    content = BUILD.read_text(encoding="utf-8")

    alternatives = "|".join(
        re.escape(name) for name in TARGETS.values()
    )

    pattern = (
        r'"//data/dictionary_koyasi:'
        rf'(?:{alternatives})"'
    )

    target = f'"//data/dictionary_koyasi:{TARGETS[profile]}"'

    updated, count = re.subn(pattern, target, content)

    if count != 1:
        raise SystemExit(
            f"Expected one dictionary target, found {count}"
        )

    if updated != content:
        BUILD.write_text(updated, encoding="utf-8")

    print(f"Profile: {profile}")
    print(f"Target: {target}")
    print("Dictionary profile is ready.")


if __name__ == "__main__":
    main()
