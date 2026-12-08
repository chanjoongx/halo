"""Measure what the branch adds since ``base_commit``, against the guide's limits (no file over 10 MB; the changed files
under 100 MB together, history included). Reads git only and changes nothing; prints JSON.

    python -X utf8 -m scripts.environments.hub.measure_changed_size [--rev HEAD] [--out <file.json>]

- ``changed_at_head``: the files added or modified since ``base_commit`` (``git diff --name-only --diff-filter=AM``),
  their bytes at the revision (``git cat-file -s``) and the largest of them.
- ``new_blobs``: every blob version reachable from the revision and not from ``base_commit``
  (``git rev-list --objects base..rev`` with ``git cat-file --batch-check``), uncompressed, and the largest.
- ``pack``: the bytes of a git pack of that range (``git pack-objects --revs --stdout``).
- ``under_competition_runs``: the share of the new blob bytes whose path is under ``competition/runs/``.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILE_LIMIT = 10 * 1000 * 1000
MB = 1000 * 1000


def _git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True, check=True).stdout


def base_commit() -> str:
    text = (ROOT / "competition" / "submission.yaml").read_text(encoding="utf-8")
    return re.search(r'^base_commit: "([0-9a-f]{40})"$', text, re.M).group(1)


def measure(rev: str) -> dict:
    base = base_commit()
    head = _git("rev-parse", rev).decode().strip()
    names = _git("diff", "--name-only", "--diff-filter=AM", "-z", base, head).decode("utf-8").split("\0")
    names = [n for n in names if n]
    specs = "".join(f"{head}:{n}\n" for n in names).encode("utf-8")
    sizes = [int(line.split()[-1]) for line in _git("cat-file", "--batch-check", data=specs).decode().splitlines()]
    changed = dict(zip(names, sizes, strict=True))

    listed = _git("rev-list", "--objects", f"{base}..{head}").decode("utf-8").splitlines()
    paths = {}
    for line in listed:
        oid, _, path = line.partition(" ")
        paths[oid] = path
    checks = _git(
        "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize)", data="\n".join(paths).encode() + b"\n"
    )
    blobs = {}
    for line in checks.decode().splitlines():
        kind, oid, size = line.split()
        if kind == "blob":
            blobs[oid] = int(size)
    blob_bytes = sum(blobs.values())
    runs_bytes = sum(size for oid, size in blobs.items() if paths[oid].startswith("competition/runs/"))
    largest_blob = max(blobs, key=blobs.get)
    pack = len(_git("pack-objects", "--revs", "--stdout", "-q", data=f"{head}\n^{base}\n".encode()))
    largest_file = max(changed, key=changed.get)
    return {
        "base_commit": base,
        "rev": head,
        "changed_at_head": {
            "files": len(changed),
            "bytes": sum(changed.values()),
            "largest": {"path": largest_file, "bytes": changed[largest_file]},
            "over_10_mb": sorted(n for n, s in changed.items() if s > FILE_LIMIT),
        },
        "new_blobs": {
            "count": len(blobs),
            "bytes": blob_bytes,
            "largest": {"path": paths[largest_blob], "bytes": blobs[largest_blob]},
            "over_10_mb": sorted(paths[o] for o, s in blobs.items() if s > FILE_LIMIT),
        },
        "pack": {"bytes": pack},
        "under_competition_runs": {"bytes": runs_bytes, "share": round(runs_bytes / blob_bytes, 3)},
        "mb": {
            "changed_at_head": round(sum(changed.values()) / MB, 1),
            "new_blobs": round(blob_bytes / MB, 1),
            "pack": round(pack / MB, 1),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rev", default="HEAD")
    parser.add_argument("--out", default=None, help="also write the JSON here")
    args = parser.parse_args()
    text = json.dumps(measure(args.rev), indent=1) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")


if __name__ == "__main__":
    main()
