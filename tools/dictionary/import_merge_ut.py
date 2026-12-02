
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from pin_dictionary_inputs import (
    read_lock,
    fingerprint,
    stage_wiki,
    patch_staged,
)

import json
import tempfile
from datetime import datetime, timezone
from itertools import islice

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[1]

LOCK = SCRIPT_DIR / "locks/daily_sources.json"
PATCH = SCRIPT_DIR / "patches/merge_ut_mozkey_local.patch"

WORK_ROOT = ROOT / "dist/dictionary/merge-ut"
OUT_DIR = ROOT / "src/data/dictionary_koyasi/generated"
BASE_DICT = ROOT / "src/data/dictionary_oss"

UPSTREAM_URL = (
    "https://github.com/utuhiro78/merge-ut-dictionaries.git"
)

UPSTREAM_REVISION = (
    "640844881690e877d0e54dff024edb8ec7b77290"
)

EXPECTED_BLOB = (
    "778e4620117aa0eda85f7572a40413e2783cef9a"
)


def run(*args, cwd=None, env=None):
    subprocess.run(
        [str(arg) for arg in args],
        cwd=cwd,
        env=env,
        check=True,
    )


def capture(*args, cwd=None):
    return subprocess.check_output(
        [str(arg) for arg in args],
        cwd=cwd,
        text=True,
    ).strip()


def check_tools():
    for tool in ("bash", "git", "python", "bzip2",
                 "rm", "mv", "cat"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"Missing tool: {tool}")

    print("Required tools: PASS")


def prepare_repository():
    lock = read_lock(LOCK)

    if lock["merge_ut"]["revision"] != UPSTREAM_REVISION:
        raise RuntimeError("Upstream revision mismatch")

    if not PATCH.is_file():
        raise FileNotFoundError(PATCH)

    check_tools()

    wiki = stage_wiki(ROOT, lock)
    print(f"Wikipedia: {wiki}")

    run_root = WORK_ROOT / f"run-{uuid.uuid4().hex}"
    repo = run_root / "merge-ut-dictionaries"

    run_root.mkdir(parents=True)

    print(f"Work directory: {run_root}")

    run("git", "-c", "core.autocrlf=false",
        "init", "-q", repo)

    run("git", "-C", repo,
        "remote", "add", "origin", UPSTREAM_URL)

    run("git", "-C", repo,
        "-c", "core.autocrlf=false",
        "fetch", "--depth", "1",
        "origin", UPSTREAM_REVISION)

    run("git", "-C", repo,
        "-c", "core.autocrlf=false",
        "checkout", "-q", "--detach", "FETCH_HEAD")

    revision = capture("git", "-C", repo,
                       "rev-parse", "HEAD")

    if revision != UPSTREAM_REVISION:
        raise RuntimeError("Git revision mismatch")

    print("Upstream revision: PASS")

    merge_script = repo / "src/merge/merge_dictionaries.py"

    blob = capture(
        "git", "-C", repo,
        "hash-object", "--", merge_script,
    )

    if blob != EXPECTED_BLOB:
        raise RuntimeError("Merge script blob mismatch")

    print("Merge script blob: PASS")

    run("git", "-C", repo, "apply",
        "--unidiff-zero", "--check", PATCH)

    run("git", "-C", repo, "apply",
        "--unidiff-zero", PATCH)

    print("Managed patch: PASS")

    run(
        sys.executable,
        SCRIPT_DIR / "tests/test_merge_ut_patch.py",
        "--script", merge_script,
    )

    print("Patch contract test: PASS")

    return run_root, repo, wiki, lock


def generate_dictionary(repo, wiki, lock):
    merge_dir = repo / "src/merge"
    make_path = merge_dir / "make.sh"
    merge_script = merge_dir / "merge_dictionaries.py"

    flags = {
        "alt_cannadic": False,
        "edict2": False,
        "jawiki": False,
        "neologd": False,
        "personal_names": False,
        "place_names": True,
        "skk_jisyo": False,
        "sudachidict": True,
        "generate_latest": False,
    }

    content = make_path.read_text(encoding="utf-8")

    for name, enabled in flags.items():
        flag = f'{name}="true"'
        pattern = rf"^#?{re.escape(flag)}$"
        replacement = flag if enabled else f"#{flag}"

        content, count = re.subn(
            pattern,
            replacement,
            content,
            flags=re.MULTILINE,
        )

        if count != 1:
            raise RuntimeError(
                f"Unexpected make.sh flag: {name} ({count})"
            )

        print(f"{name}: {'ON' if enabled else 'OFF'}")

    header, separator, body = content.partition("\n")

    if not header.startswith("#!") or not separator:
        raise RuntimeError("Unexpected make.sh header")

    content = header + "\nset -eo pipefail\n" + body

    make_path.write_text(
        content,
        encoding="utf-8",
        newline="\n",
    )

    patch_staged(make_path, merge_script, lock)

    print("Pinned dictionary inputs: PASS")

    if not (BASE_DICT / "id.def").is_file():
        raise RuntimeError("Missing id.def")

    if not list(BASE_DICT.glob("dictionary0*.txt")):
        raise RuntimeError("Missing base dictionaries")

    env = os.environ.copy()
    env["MOZKEY_DICTIONARY_OSS_DIR"] = str(BASE_DICT)
    env["MOZKEY_JAWIKI_INDEX_BZ2"] = str(wiki)

    print("Generating Merge-UT dictionary...")

    run(
        "bash",
        "--noprofile",
        "--norc",
        "./make.sh",
        cwd=merge_dir,
        env=env,
    )

    for child in lock["merge_ut"]["children"]:
        child_path = merge_dir / child["name"]

        revision = capture(
            "git", "-C", child_path,
            "rev-parse", "HEAD",
        )

        if revision != child["revision"]:
            raise RuntimeError(
                f"Child revision mismatch: {child['name']}"
            )

        print(f"{child['name']}: PASS")

    generated = merge_dir / "mozcdic-ut.txt"

    if not generated.is_file():
        raise FileNotFoundError(generated)

    if generated.stat().st_size == 0:
        raise RuntimeError("Generated dictionary is empty")

    with generated.open(encoding="utf-8") as file:
        first_line = file.readline().rstrip("\r\n")

        if len(first_line.split("\t")) != 5:
            raise RuntimeError("Invalid dictionary format")

    print(f"Generated: {generated}")
    print(f"Bytes: {generated.stat().st_size:,}")
    print("Dictionary generation: PASS")

    return generated


def save_dictionary(generated, repo, wiki, lock):
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    out_file = OUT_DIR / "mozcdic-ut-safe.txt"
    sample_file = OUT_DIR / "mozcdic-ut-sample.txt"

    size, sha256 = fingerprint(generated)

    with generated.open(encoding="utf-8") as file:
        line_count = sum(1 for _ in file)

    if size == 0 or line_count == 0:
        raise RuntimeError("Empty dictionary")

    with tempfile.TemporaryDirectory(dir=OUT_DIR) as directory:
        stage = Path(directory)

        full_tmp = stage / out_file.name
        sample_tmp = stage / sample_file.name

        shutil.copyfile(generated, full_tmp)

        if fingerprint(full_tmp) != (size, sha256):
            raise RuntimeError("Staged dictionary mismatch")

        with full_tmp.open(encoding="utf-8") as source:
            with sample_tmp.open("w", encoding="utf-8") as output:
                output.writelines(islice(source, 5000))

        if sample_tmp.stat().st_size == 0:
            raise RuntimeError("Empty sample dictionary")

        inputs = [
            BASE_DICT / "id.def",
            *sorted(BASE_DICT.glob("dictionary0*.txt")),
        ]

        manifest = {
            "upstream_repository": UPSTREAM_URL,
            "upstream_revision": UPSTREAM_REVISION,
            "upstream_merge_script_blob": EXPECTED_BLOB,
            "mozkey_patch_sha256": fingerprint(PATCH)[1].lower(),
            "daily_input_lock_sha256": fingerprint(LOCK)[1].lower(),
            "wikipedia_snapshot": lock["wikipedia"]["snapshot"],
            "wikipedia_sha256": fingerprint(wiki)[1].lower(),
            "wikipedia_url": lock["wikipedia"]["url"],
            "dictionary_inputs": [
                {
                    "path": path.name,
                    "sha256": fingerprint(path)[1].lower(),
                }
                for path in inputs
            ],
            "dependent_repositories": [
                {
                    "name": child["name"],
                    "revision": capture(
                        "git", "-C",
                        repo / "src/merge" / child["name"],
                        "rev-parse", "HEAD",
                    ),
                }
                for child in lock["merge_ut"]["children"]
            ],
            "output_file": out_file.name,
            "output_sha256": sha256.lower(),
            "output_lines": line_count,
            "generated_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
        }

        manifest_tmp = stage / "merge-ut-source.json"

        manifest_tmp.write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )

        os.replace(full_tmp, out_file)
        os.replace(sample_tmp, sample_file)
        os.replace(manifest_tmp, OUT_DIR / manifest_tmp.name)

    print(f"Output: {out_file}")
    print(f"Lines: {line_count:,}")
    print(f"Bytes: {size:,}")
    print(f"SHA256: {sha256}")
    print("Dictionary export: PASS")


def main():
    run_root, repo, wiki, lock = prepare_repository()

    generated = generate_dictionary(repo, wiki, lock)

    save_dictionary(generated, repo, wiki, lock)

    shutil.rmtree(run_root)

    print("Work directory cleanup: PASS")
    print("Merge-UT import: PASS")


if __name__ == "__main__":
    main()
