"""The entry's six Hub repos, the files each must hold as its committed manifest records them at ``HEAD``, and the
comparison of a repo's files on the Hub with that record (LFS files by their SHA-256, the others downloaded and hashed).
"""

import hashlib
import json
import os
import subprocess

from huggingface_hub import HfApi, hf_hub_download
from huggingface_hub.errors import RepositoryNotFoundError

OWNER = "chanjoongx"
# Each Hub repo and its type; the only repos a stage may make public.
HUB_REPOS = {
    "toolworlds-qwen3-4b-lora": "model",
    "toolworlds-train": "dataset",
    "toolworlds-eval": "dataset",
    "toolworlds-evidence": "dataset",
    "toolworlds-trajectories": "dataset",
    "toolworlds-demo": "space",
}
# The public repos whose files a later stage may replace, only with an explicit flag: the trajectory archive, repacked
# after the X post, and the Space, whose writeup page changed after it went public.
REPLACEABLE_PUBLIC = frozenset({f"{OWNER}/toolworlds-trajectories", f"{OWNER}/toolworlds-demo"})
# The record of the trajectory archive on the Hub: its bytes and sha256.
TRAJECTORIES_SUMMARY = "competition/runs/14-trajectories/summary.json"


def reject_public_replace(repo_id: str, replace_public: bool) -> None:
    """Raise when ``replace_public`` asks to replace the files of a repo outside ``REPLACEABLE_PUBLIC``."""
    if replace_public and repo_id not in REPLACEABLE_PUBLIC:
        raise RuntimeError(
            f"{repo_id} is not one of {sorted(REPLACEABLE_PUBLIC)}: refusing to replace files of a public repo"
        )


def _show(path: str) -> bytes:
    return subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, check=True).stdout


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def expected_hub() -> dict[str, dict]:
    """Each repo id with its type and the files it must hold, ``{path: [bytes, sha256]}``, as committed at ``HEAD``."""
    expected = {}
    for name, kind in HUB_REPOS.items():
        folder = f"competition/hub/{name}"
        if name == "toolworlds-trajectories":
            summary = json.loads(_show(TRAJECTORIES_SUMMARY))["archive"]
            card = _show(f"{folder}/README.md")
            files = {
                "trajectories.tar.gz": [summary["bytes"], summary["sha256"]],
                "README.md": [len(card), hashlib.sha256(card).hexdigest()],
            }
        else:
            spec = json.loads(_show(f"{folder}/manifest.json"))
            files = {path: [entry["bytes"], entry["sha256"]] for path, entry in spec["files"].items()}
        expected[f"{OWNER}/{name}"] = {"type": kind, "files": files}
    return expected


def compare_repo(api: HfApi, repo_id: str, spec: dict) -> dict:
    """Read-only: the files of ``repo_id`` on the Hub against ``spec`` (its type and expected files); ``problems`` names
    every file missing, extra or different."""
    try:
        info = api.repo_info(repo_id, repo_type=spec["type"], files_metadata=True)
    except RepositoryNotFoundError:
        return {"exists": False}
    found, problems = {}, []
    for sibling in info.siblings:
        if sibling.rfilename == ".gitattributes":
            continue
        if sibling.lfs:
            found[sibling.rfilename] = [sibling.size, sibling.lfs.sha256]
        else:
            path = hf_hub_download(repo_id, sibling.rfilename, repo_type=spec["type"], revision=info.sha)
            found[sibling.rfilename] = [os.path.getsize(path), _sha256(path)]
    for path in sorted(set(spec["files"]) | set(found)):
        if path not in found:
            problems.append(f"missing on the Hub: {path}")
        elif path not in spec["files"]:
            problems.append(f"not in the manifest: {path}")
        elif found[path] != spec["files"][path]:
            problems.append(f"differs: {path} (Hub {found[path][0]} bytes, manifest {spec['files'][path][0]})")
    return {"exists": True, "private": info.private, "sha": info.sha, "files": len(found), "problems": problems}
