"""The public branch: the history of ``work`` under the guide's 100 MB, without losing a commit (stage 14).

``move`` commits, on ``work``, the removal of the raw run files nothing else names, listed in ``competition/runs/MOVED.md``
for the evidence dataset's ``runs/``; ``build`` rewrites ``base_commit..work`` with git filter-repo into a branch whose tip
tree is work's: no commit holds a moved file, only the last holds ``runs.jsonl``, and every commit, the merge, every
message, author and date stay, while Halo's commits keep their ids. ``plan`` and ``check`` only read; ``--dry-run`` makes
``move`` and ``build`` say what they would do and change nothing.

    python -X utf8 -m scripts.environments.hub.build_public_branch plan [--rev work] [--out plan.json]
    python -X utf8 -m scripts.environments.hub.build_public_branch move [--dry-run]
    python -X utf8 -m scripts.environments.hub.build_public_branch stage-moved --out <folder>
    python -X utf8 -m scripts.environments.hub.build_public_branch build --branch public [--dry-run]
    python -X utf8 -m scripts.environments.hub.build_public_branch check --branch public [--out checks.json]

``build`` needs ``git_filter_repo`` (``pip install git-filter-repo==2.47.0``) and rewrites only the branch it names, in the
clone it runs in; it adds ``competition/COMMIT-MAP.md`` to ``work`` between its two passes, which must agree.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from scripts.environments.hub.measure_changed_size import base_commit, measure

ROOT = Path(__file__).resolve().parents[3]
RUNS = "competition/runs/"
RAW_SUFFIXES = (".log", ".jsonl", ".json.gz")
CODE_SUFFIXES = (".py", ".sh")
SQUASHED = ("competition/runs/runs.jsonl",)
MOVED_MD = "competition/runs/MOVED.md"
COMMIT_MAP = "competition/COMMIT-MAP.md"
EVIDENCE = "chanjoongx/toolworlds-evidence"
HISTORY_LIMIT = 100 * 1000 * 1000
SOURCE_BRANCH = "work"
SAMPLED_COMMITS = 10
COMMIT_FIELDS = "%B%x00%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI"
TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def _git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, input=data, capture_output=True, check=True).stdout


def _rev(rev: str) -> str:
    return _git("rev-parse", "--verify", f"{rev}^{{commit}}").decode().strip()


def _tree(rev: str) -> dict[str, tuple[str, str, int]]:
    """Path to (mode, blob id, bytes) for every file of ``rev``."""
    files = {}
    for entry in _git("ls-tree", "-r", "-l", "-z", rev).decode("utf-8").split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode, kind, oid, size = meta.split()
        if kind == "blob":
            files[path] = (mode, oid, int(size))
    return files


def _contents(oids: list[str]) -> dict[str, bytes]:
    """The bytes of each blob, read in one ``git cat-file --batch``."""
    out = _git("cat-file", "--batch", data="".join(f"{oid}\n" for oid in oids).encode())
    found, at = {}, 0
    while at < len(out):
        header_end = out.index(b"\n", at)
        oid, _, size = out[at:header_end].decode().split()
        start = header_end + 1
        found[oid] = out[start : start + int(size)]
        at = start + int(size) + 1
    return found


def _is_raw_run_file(path: str) -> bool:
    return path.startswith(RUNS) and "/" in path[len(RUNS) :] and path.endswith(RAW_SUFFIXES)


def plan(rev: str) -> dict:
    """The files ``move`` would take out of ``rev``: every raw run record (``.log``, ``.jsonl``, ``.json.gz`` inside a run
    folder) that no other committed file names by its path (``<folder>/<file>``, or ``<file>`` in a file of its own
    folder) and whose run folder no script outside ``competition/runs/`` names. Read-only."""
    head = _rev(rev)
    base = base_commit()
    tree = _tree(head)
    ours = [p for p in _git("diff", "--name-only", "-z", base, head).decode("utf-8").split("\0") if p in tree]
    readers = [p for p in ours if p not in SQUASHED and not p.endswith(RAW_SUFFIXES)]
    blobs = _contents(sorted({tree[p][1] for p in readers}))
    texts = {}
    for path in readers:
        data = blobs[tree[path][1]]
        if b"\0" not in data:
            texts[path] = data.decode("utf-8", "replace")
    code = {p: t for p, t in texts.items() if not p.startswith(RUNS) and p.endswith(CODE_SUFFIXES)}
    moved, kept = [], {}
    for path in sorted(p for p in tree if _is_raw_run_file(p)):
        rel = path[len(RUNS) :]
        folder, name = rel.split("/", 1)
        own = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w-])")
        full = re.compile(rf"(?<![\w.-]){re.escape(rel)}(?![\w-])")
        named_by = [
            doc
            for doc, text in texts.items()
            if (rel in text and full.search(text)) or (doc.startswith(f"{RUNS}{folder}/") and own.search(text))
        ]
        folder_pattern = re.compile(rf"(?<![\w.-]){re.escape(folder)}(?![\w-])")
        read_by = [doc for doc, text in code.items() if folder_pattern.search(text)]
        if named_by or read_by:
            kept[path] = (named_by or read_by)[:3]
        else:
            moved.append(path)
    moved_set = set(moved)
    contents = _contents(sorted({tree[p][1] for p in moved}))
    rows = []
    for path in moved:
        data = contents[tree[path][1]]
        rows.append({"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    projected = _projected_bytes(base, head, moved_set, {p: tree[p][1] for p in SQUASHED if p in tree})
    return {
        "rev": head,
        "base_commit": base,
        "rule": " ".join(plan.__doc__.replace(" Read-only.", "").split()),
        "moved": rows,
        "moved_bytes": sum(r["bytes"] for r in rows),
        "kept_raw": len(kept),
        "squashed": [p for p in SQUASHED if p in tree],
        "history_bytes_now": projected["now"],
        "history_bytes_projected": projected["after"],
    }


def _projected_bytes(base: str, head: str, moved: set[str], squashed_tip: dict[str, str]) -> dict:
    """New blob bytes since ``base`` now and with the moved paths gone and the squashed ones only at their tip version
    (each blob counted once, under the first path ``git rev-list --objects`` gives it)."""
    pairs = [
        line.partition(" ") for line in _git("rev-list", "--objects", f"{base}..{head}").decode("utf-8").splitlines()
    ]
    checks = _git("cat-file", "--batch-check", data="".join(f"{oid}\n" for oid, _, _ in pairs).encode())
    sizes = {}
    for line in checks.decode().splitlines():
        oid, kind, size = line.split()
        if kind == "blob":
            sizes[oid] = int(size)
    now = after = 0
    for oid, _, path in pairs:
        if oid not in sizes:
            continue
        now += sizes[oid]
        if path in moved or (path in squashed_tip and oid != squashed_tip[path]):
            continue
        after += sizes[oid]
    return {"now": now, "after": after}


def _moved_md(found: dict) -> str:
    rows = "\n".join(f"| `{r['path']}` | {r['bytes']} | `{r['sha256']}` |" for r in found["moved"])
    return f"""# Run files kept in the evidence dataset

To keep the history of the public branch under the guide's 100 MB, its commits hold none of the {len(found["moved"])} files
below ({found["moved_bytes"]} bytes). They are raw run records (`.log`, `.jsonl` and `.json.gz` files in a run folder)
that no other committed file names by its path and whose run folder no script outside `competition/runs/` names. Each
one is in the dataset [{EVIDENCE}](https://huggingface.co/datasets/{EVIDENCE}) under `runs/`, at its path below
`competition/runs/`, with the bytes and sha256 listed here; a script in `competition/runs/` that reads one of them reads
it from there. The files are as they were in commit `{found["rev"]}`, the commit before the one that adds this list, on
the private branch `{SOURCE_BRANCH}`, which keeps the full history.

| Path | Bytes | sha256 |
|---|---|---|
{rows}
"""


def _moved_rows(rev: str) -> tuple[str, list[dict]]:
    """The source commit and rows of ``MOVED.md`` at ``rev``."""
    text = _git("show", f"{rev}:{MOVED_MD}").decode("utf-8")
    source = re.search(r"in commit `([0-9a-f]{40})`", text).group(1)
    rows = [
        {"path": m.group(1), "bytes": int(m.group(2)), "sha256": m.group(3)}
        for m in re.finditer(r"^\| `([^`]+)` \| (\d+) \| `([0-9a-f]{64})` \|$", text, re.M)
    ]
    return source, rows


def _require_clean_work() -> str:
    branch = _git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
    if branch != SOURCE_BRANCH:
        raise SystemExit(f"check out {SOURCE_BRANCH} first (HEAD is {branch})")
    if _git("status", "--porcelain", "--untracked-files=no").strip():
        raise SystemExit("the working tree has uncommitted changes: commit or stash them first")
    return _rev("HEAD")


def _commit(message: str) -> str:
    _git("commit", "-q", "-F", "-", data=f"{message}\n\n{TRAILER}\n".encode())
    return _rev("HEAD")


def move(dry_run: bool) -> dict:
    """On ``work``: write ``MOVED.md``, remove the moved files and commit both."""
    head = _require_clean_work()
    found = plan(head)
    summary = {"from": head, "files": len(found["moved"]), "bytes": found["moved_bytes"]}
    if dry_run or not found["moved"]:
        return {**summary, "dry_run": dry_run}
    (ROOT / MOVED_MD).write_text(_moved_md(found), encoding="utf-8", newline="\n")
    listed = "".join(f"{r['path']}\0" for r in found["moved"]).encode("utf-8")
    _git("rm", "-q", "--pathspec-from-file=-", "--pathspec-file-nul", data=listed)
    _git("add", MOVED_MD)
    message = (
        f"Move {len(found['moved'])} raw run files to the evidence dataset's runs/ (competition/runs/MOVED.md)\n\n"
        f"They keep the public branch's history under 100 MB; the rule and each file's bytes and sha256 are in\n"
        f"MOVED.md, and this branch keeps them in its history."
    )
    return {**summary, "commit": _commit(message)}


def stage_moved(out: Path) -> dict:
    """Write each file ``MOVED.md`` lists, from its source commit, to ``<out>/runs/<path below competition/runs/>``,
    checking bytes and sha256; refuses a folder that is not empty."""
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty")
    source, rows = _moved_rows("HEAD")
    tree = _tree(source)
    contents = _contents(sorted({tree[r["path"]][1] for r in rows}))
    for row in rows:
        data = contents[tree[row["path"]][1]]
        if len(data) != row["bytes"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise SystemExit(f"{row['path']} at {source} differs from MOVED.md")
        target = out / "runs" / row["path"][len(RUNS) :]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return {"source": source, "files": len(rows), "bytes": sum(r["bytes"] for r in rows), "out": str(out)}


def _filter(branch: str, tip: str, moved: set[str], restore: dict[str, tuple[str, str]]) -> dict[str, str]:
    """One git filter-repo pass over ``base_commit..<branch>`` (reset to ``tip``): every change to a moved or squashed path
    is dropped, and the last commit gets the squashed files of ``restore`` (path to mode and blob). Returns the commit
    map, old id to new id."""
    import git_filter_repo as fr  # noqa: PLC0415 - installed only where the public branch is built

    _git("branch", "-f", branch, tip)
    shutil.rmtree(ROOT / ".git" / "filter-repo", ignore_errors=True)
    dropped = moved | set(SQUASHED)

    def keep_only(commit, _metadata) -> None:
        changes = [c for c in commit.file_changes if c.filename is None or c.filename.decode("utf-8") not in dropped]
        if commit.original_id.decode() == tip:
            changes += [
                fr.FileChange(b"M", p.encode(), oid.encode(), mode.encode()) for p, (mode, oid) in restore.items()
            ]
        commit.file_changes = changes

    args = fr.FilteringOptions.parse_args(
        [
            "--force",
            "--quiet",
            "--refs",
            f"^{base_commit()}",
            f"refs/heads/{branch}",
            "--prune-empty",
            "never",
            "--prune-degenerate",
            "never",
            "--preserve-commit-hashes",
            "--preserve-commit-encoding",
            "--replace-refs",
            "delete-no-add",
        ],  # fmt: skip
        error_on_empty=False,
    )
    here = os.getcwd()
    os.chdir(ROOT)
    try:
        fr.RepoFilter(args, commit_callback=keep_only).run()
    finally:
        os.chdir(here)
    pairs = (ROOT / ".git" / "filter-repo" / "commit-map").read_text(encoding="utf-8").split("\n")[1:]
    return dict(line.split() for line in pairs if line.strip())


def _commit_map_md(source_tip: str, mapping: dict[str, str]) -> str:
    order = _git("rev-list", "--reverse", "--topo-order", f"{base_commit()}..{source_tip}").decode().split()
    rows = "\n".join(f"| `{old}` | `{mapping[old]}` |" for old in order)
    return f"""# Commit map: the private `{SOURCE_BRANCH}` branch and the public branch

The public branch is `{SOURCE_BRANCH}` of the private repository rewritten by
`scripts/environments/hub/build_public_branch.py`, so that its history fits the guide's 100 MB: the raw run files that
`competition/runs/MOVED.md` lists are in none of its commits, and `competition/runs/runs.jsonl` is only in its last one.
Every commit keeps its message, author, committer and both dates, the merge stays a merge, and Halo's commits before
`base_commit` keep their ids. Each row pairs a commit of `{SOURCE_BRANCH}` with its rewrite, oldest first. The commit that
adds this file is not listed: its rewrite is the public branch's tip, whose tree is the same as `{SOURCE_BRANCH}`'s.

| {SOURCE_BRANCH} | public |
|---|---|
{rows}
"""


def build(branch: str, dry_run: bool) -> dict:
    """Two passes: the first maps every commit of ``work`` to its rewrite, ``COMMIT-MAP.md`` is committed on ``work``,
    the second rewrites ``work`` with it and must give every listed commit the same rewrite."""
    if branch == SOURCE_BRANCH:
        raise SystemExit(f"the public branch cannot be {SOURCE_BRANCH}, which is never rewritten")
    tip = _require_clean_work()
    _, rows = _moved_rows(tip)
    moved = {r["path"] for r in rows}
    commits = int(_git("rev-list", "--count", f"{base_commit()}..{tip}"))
    summary = {"work": tip, "branch": branch, "commits": commits, "moved": len(moved), "squashed": list(SQUASHED)}
    if dry_run:
        return {**summary, "dry_run": True}
    first = _filter(branch, tip, moved, {})
    (ROOT / COMMIT_MAP).write_text(_commit_map_md(tip, first), encoding="utf-8", newline="\n")
    _git("add", COMMIT_MAP)
    mapped_tip = _commit(
        f"Commit map of the public branch ({COMMIT_MAP})\n\nPass one of build_public_branch.py over {tip}."
    )
    tree = _tree(mapped_tip)
    second = _filter(branch, mapped_tip, moved, {p: tree[p][:2] for p in SQUASHED if p in tree})
    differ = sorted(old for old, new in first.items() if second.get(old) != new)
    if differ:
        raise SystemExit(f"the two passes disagree on {len(differ)} commits, first {differ[0]}")
    return {**summary, "map_commit": mapped_tip, "mapped": len(first), "public_tip": _rev(branch)}


def _changed_paths(rev_range: str) -> set[str]:
    out = _git("log", "-m", "--name-only", "--format=", "-z", rev_range).decode("utf-8")
    return {p.strip("\n") for p in out.split("\0") if p.strip("\n")}


def _boundary(base: str, rev: str) -> list[str]:
    """The parents outside ``base..rev``: Halo's commits our first commits and the merge start from."""
    return sorted(
        line[1:] for line in _git("rev-list", "--boundary", f"{base}..{rev}").decode().split() if line[0] == "-"
    )


def _merges(base: str, rev: str) -> list[list[str]]:
    return [line.split() for line in _git("rev-list", "--merges", "--parents", f"{base}..{rev}").decode().splitlines()]


def _fields(rev: str) -> bytes:
    return _git("show", "-s", f"--format={COMMIT_FIELDS}", rev)


def check(branch: str) -> dict:
    """Read-only: the public branch against ``work`` and the rules above."""
    base, work, public = base_commit(), _rev(SOURCE_BRANCH), _rev(branch)
    _, rows = _moved_rows(work)
    moved = {r["path"] for r in rows}
    listed = _git("show", f"{work}:{COMMIT_MAP}").decode()
    mapping = dict(re.findall(r"^\| `([0-9a-f]{40})` \| `([0-9a-f]{40})` \|$", listed, re.M))
    boundary = {SOURCE_BRANCH: _boundary(base, work), branch: _boundary(base, public)}
    merges = {SOURCE_BRANCH: _merges(base, work), branch: _merges(base, public)}
    squashed_in = {
        path: sorted(set(_git("log", "-m", "--format=%H", f"{base}..{public}", "--", path).decode().split()))
        for path in SQUASHED
    }
    in_base = set(_tree(base))
    order = list(mapping)
    sample = [order[i * (len(order) - 1) // (SAMPLED_COMMITS - 1)] for i in range(SAMPLED_COMMITS)]
    sampled = {old: _fields(old) == _fields(mapping[old]) for old in sample}
    sizes = {SOURCE_BRANCH: measure(work), branch: measure(public)}
    count = {
        rev: int(_git("rev-list", "--count", rev)) for rev in (work, public, f"{base}..{work}", f"{base}..{public}")
    }
    before_map = set(_git("rev-list", f"{base}..{work}~1").decode().split())
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", base, public], cwd=ROOT, check=False)
    same_merges = len(merges[SOURCE_BRANCH]) == len(merges[branch]) and all(
        len(a) == len(b) and a[2:] == b[2:] for a, b in zip(merges[SOURCE_BRANCH], merges[branch], strict=True)
    )
    public_sizes = sizes[branch]
    results = {
        "tip trees equal": _git("rev-parse", f"{work}^{{tree}}") == _git("rev-parse", f"{public}^{{tree}}"),
        "commit counts equal": count[work] == count[public],
        "commits since base_commit equal": count[f"{base}..{work}"] == count[f"{base}..{public}"],
        "base_commit is an ancestor": ancestor.returncode == 0,
        "Halo parents unchanged (range boundary)": boundary[SOURCE_BRANCH] == boundary[branch],
        "merges kept, with their parents outside the range": same_merges,
        "moved files in no commit": not (moved & (_changed_paths(f"{base}..{public}") | in_base)),
        "squashed files only in the last commit": all(
            found == [public] and path not in in_base for path, found in squashed_in.items()
        ),
        "every work commit before the map is mapped": set(mapping) == before_map,
        f"{SAMPLED_COMMITS} sampled commits keep message, author, committer and dates": all(sampled.values()),
        "public history under 100 MB": public_sizes["new_blobs"]["bytes"] < HISTORY_LIMIT,
        "no file over 10 MB": not public_sizes["new_blobs"]["over_10_mb"]
        and not public_sizes["changed_at_head"]["over_10_mb"],
    }
    return {
        "work": work,
        "public": public,
        "results": results,
        "counts": count,
        "merges": merges,
        "boundary": boundary,
        "squashed_in": squashed_in,
        "sampled": sampled,
        "mb": {name: s["mb"] for name, s in sizes.items()},
        "pack_bytes": {name: s["pack"]["bytes"] for name, s in sizes.items()},
        "passed": all(results.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--rev", default=SOURCE_BRANCH)
    p.add_argument("--out")
    p = sub.add_parser("move")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("stage-moved")
    p.add_argument("--out", required=True)
    p = sub.add_parser("build")
    p.add_argument("--branch", required=True)
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("check")
    p.add_argument("--branch", required=True)
    p.add_argument("--out")
    args = parser.parse_args()
    if args.command == "plan":
        result = plan(args.rev)
        if args.out:
            Path(args.out).write_text(json.dumps(result, indent=1), encoding="utf-8")
        result = {k: v for k, v in result.items() if k != "moved"} | {"moved_files": len(result["moved"])}
    elif args.command == "move":
        result = move(args.dry_run)
    elif args.command == "stage-moved":
        result = stage_moved(Path(args.out))
    elif args.command == "build":
        result = build(args.branch, args.dry_run)
    else:
        result = check(args.branch)
        if args.out:
            Path(args.out).write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))
    if args.command == "check" and not result["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
