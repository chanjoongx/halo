"""Stage 11's Hub work on Modal: read the private run bucket, stage the files of each Hub repo on the Volume, and publish
a staged folder that was scanned on the host to a private repo of the token's own account.

Every Hub call runs in a CPU container holding ``HF_TOKEN`` as a Modal secret read from ``.env`` at launch; nothing here
prints it. ``publish`` uploads only files whose SHA-256 matches the scan manifest committed with the launch, and refuses
a repo that exists and is public.

    MODAL_PROFILE=halo TZ=KST-9 modal run -m scripts.environments.hub.modal_hub_toolworlds::inventory \\
        --prefixes runs/08-m-20261204T165055Z/train --stage 11
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::fetch --pairs <bucket path>=<Volume path>,... --stage 11
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::build --command "<command>" --label <label> --stage 11
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::publish --repo <owner/name> --repo-type model \\
        --folder /mnt/halo/hub/staged/<name> --manifest competition/hub/<name>/manifest.json --stage 11
    DEMO_PROXY_TOKEN_FILE=<token json> MODAL_PROFILE=halo TZ=KST-9 \\
        modal run -m ...::space_secret --repo <owner/space> --variables '{"DEMO_ENDPOINT_URL": "<url>"}' --stage 11
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::moved_check --stage 14
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::make_public --repo <owner/name> --stage 14
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::publish_trajectories --repo <owner/name> \\
        --folder /mnt/halo/hub/staged/<folder> --summary competition/runs/<run>/summary.json --stage 14 [--replace-public]
    MODAL_PROFILE=halo TZ=KST-9 modal run -m ...::space_check --repo <owner/space> --runs '[["hotel", "open", 1]]' \\
        --stage 11
"""

import datetime
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time

import modal
from huggingface_hub import HfApi, snapshot_download
from huggingface_hub.errors import HfHubHTTPError

from scripts.environments.hub.build_public_branch import EVIDENCE, RUNS, moved_rows
from scripts.environments.hub.hub_repos import (
    HUB_REPOS,
    OWNER,
    compare_repo,
    expected_hub,
    reject_public_replace,
)
from scripts.environments.inference.modal_toolworlds import (
    _ARCHIVE,
    CHECKOUT_ARCHIVE,
    COMMIT,
    MOUNT,
    RUN_LOG,
    hf_secret,
    volume,
)

BUCKET = "toolworlds-runs"
STAGED = f"{MOUNT}/hub/staged"
# The Space hardware a stage may pick: the free kinds only (cpu-basic; ZeroGPU, free with PRO).
FREE_SPACE_HARDWARE = ("cpu-basic", "zero-a10g")

app = modal.App("toolworlds-hub")
hub_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("huggingface_hub==2.5.0", "pyarrow==21.0.0", "gradio_client==2.7.2")
    .env({"PYTHONPATH": "/workspace", "TOOLWORLDS_COMMIT": COMMIT})
)
if _ARCHIVE is not None:
    hub_image = hub_image.add_local_file(_ARCHIVE, CHECKOUT_ARCHIVE)
with hub_image.imports():
    import httpx
    from gradio_client import Client

# Modal's proxy token, the demo server's only credential, read at launch from the local file DEMO_PROXY_TOKEN_FILE names
# (the JSON `modal workspace proxy-tokens create --json` prints); only space_settings holds it.
demo_values = {}
if modal.is_local() and os.environ.get("DEMO_PROXY_TOKEN_FILE"):
    with open(os.environ["DEMO_PROXY_TOKEN_FILE"], encoding="utf-8") as handle:
        proxy = json.load(handle)
    demo_values["DEMO_PROXY_TOKEN"] = f"{proxy['Modal-Key']}.{proxy['Modal-Secret']}"
demo_key = modal.Secret.from_dict(demo_values)


def _install_checkout() -> None:
    """The uploaded checkout at ``/workspace``, the working directory of every command."""
    os.makedirs("/workspace", exist_ok=True)
    with tarfile.open(CHECKOUT_ARCHIVE) as archive:
        archive.extractall("/workspace", filter="data")
    os.chdir("/workspace")


def _bucket_id(api: HfApi) -> str:
    """The token's own run bucket; refuses a public one."""
    bucket_id = f"{api.whoami()['name']}/{BUCKET}"
    if not api.bucket_info(bucket_id).private:
        raise RuntimeError(f"bucket {bucket_id} is public: refusing to read it for a private stage")
    return bucket_id


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _folder_files(folder: str) -> dict[str, dict]:
    """Every file under ``folder`` by its path relative to it, with size and SHA-256."""
    files = {}
    for root, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, folder).replace(os.sep, "/")
            files[relative] = {"bytes": os.path.getsize(path), "sha256": _sha256(path)}
    return dict(sorted(files.items()))


def _git_blob_id(path: str) -> str:
    """The id git gives the file's bytes, which the Hub reports for a file kept outside LFS."""
    with open(path, "rb") as handle:
        data = handle.read()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


@app.function(image=hub_image, secrets=[hf_secret], cpu=1, memory=2048, timeout=600)
def list_bucket(prefixes: list[str]) -> list[dict]:
    """Path and size of every file under each prefix of the run bucket."""
    api = HfApi()
    bucket_id = _bucket_id(api)
    listed = []
    for prefix in prefixes:
        for entry in api.list_bucket_tree(bucket_id, prefix=prefix, recursive=True):
            if hasattr(entry, "size"):
                listed.append({"path": entry.path, "bytes": entry.size})
    return listed


@app.function(image=hub_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def copy_from_bucket(pairs: list[list[str]]) -> list[dict]:
    """Copy each bucket path (a file, or every file under a folder) to its Volume path; returns what landed."""
    api = HfApi()
    bucket_id = _bucket_id(api)
    copied = []
    for source, target in pairs:
        entries = [e for e in api.list_bucket_tree(bucket_id, prefix=source, recursive=True) if hasattr(e, "size")]
        if not entries:
            raise FileNotFoundError(f"nothing in bucket {bucket_id} under {source}")
        files = []
        for entry in entries:
            relative = os.path.relpath(entry.path, source) if entry.path != source else os.path.basename(source)
            files.append((entry.path, os.path.join(target, relative)))
        for _, local in files:
            os.makedirs(os.path.dirname(local), exist_ok=True)
        api.download_bucket_files(bucket_id, files, raise_on_missing_files=True)
        copied += [{"source": s, "target": t, "bytes": os.path.getsize(t)} for s, t in files]
    volume.commit()
    return copied


@app.function(image=hub_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def copy_to_bucket(pairs: list[list[str]]) -> list[dict]:
    """Copy each Volume folder to its bucket path (new and changed files); returns the files listed there after."""
    api = HfApi()
    bucket_id = _bucket_id(api)
    volume.reload()
    listed = []
    for source, target in pairs:
        if not os.path.isdir(source):
            raise FileNotFoundError(f"no folder {source} on the Volume")
        api.sync_bucket(source, f"hf://buckets/{bucket_id}/{target}", quiet=True)
        entries = api.list_bucket_tree(bucket_id, prefix=target, recursive=True)
        listed += [{"path": e.path, "bytes": e.size} for e in entries if hasattr(e, "size")]
    return listed


@app.function(image=hub_image, volumes={MOUNT: volume}, cpu=4, memory=16384, timeout=3600)
def run_command(command: str) -> dict:
    """One command on the uploaded checkout, with the Volume at ``/mnt/halo``; no token."""
    _install_checkout()
    started = time.monotonic()
    done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=3500, cwd="/workspace")
    volume.commit()
    return {
        "command": command,
        "returncode": done.returncode,
        "seconds": round(time.monotonic() - started, 1),
        "output": done.stdout + done.stderr,
    }


@app.function(image=hub_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=2, memory=4096, timeout=3600)
def upload_folder(
    repo_id: str,
    repo_type: str,
    folder: str,
    manifest: dict,
    message: str,
    hardware: str = "cpu-basic",
    replace_public: bool = False,
) -> dict:
    """Upload ``folder`` to the private repo ``repo_id`` when its files are exactly the manifest's, byte for byte;
    creates the repo private, and refuses one that is public. A Space runs on ``hardware``, one of the free kinds.

    ``replace_public`` replaces the files of a repo in ``REPLACEABLE_PUBLIC`` after it went public; it is refused for
    any other repo, and for those while they are still private."""
    reject_public_replace(repo_id, replace_public)
    if hardware not in FREE_SPACE_HARDWARE:
        raise RuntimeError(f"Space hardware {hardware!r} is not free: pick one of {FREE_SPACE_HARDWARE}")
    _install_checkout()
    volume.reload()
    found = _folder_files(folder)
    expected = {path: {"bytes": f["bytes"], "sha256": f["sha256"]} for path, f in manifest["files"].items()}
    if found != expected:
        differ = sorted(set(found) ^ set(expected) | {p for p in found if p in expected and found[p] != expected[p]})
        raise RuntimeError(f"{folder} differs from the scanned manifest in {len(differ)} files: {differ[:5]}")
    api = HfApi()
    if repo_id.split("/")[0] != api.whoami()["name"]:
        raise RuntimeError(f"{repo_id} is not under the token's own account")
    space = {"space_sdk": "gradio", "space_hardware": hardware} if repo_type == "space" else {}
    api.create_repo(repo_id, repo_type=repo_type, private=True, exist_ok=True, **space)
    public = not api.repo_info(repo_id, repo_type=repo_type).private
    if public != replace_public:
        raise RuntimeError(
            f"{repo_id} is {'public' if public else 'private'}: refusing (replace_public={replace_public})"
        )
    if repo_type == "space" and api.get_space_runtime(repo_id).requested_hardware != hardware:
        api.request_space_hardware(repo_id, hardware)
    # The repo holds exactly the manifest: a file it no longer lists (a renamed figure) goes in the same commit.
    stale = sorted(
        p for p in api.list_repo_files(repo_id, repo_type=repo_type) if p not in expected and p != ".gitattributes"
    )
    commit = api.upload_folder(
        repo_id=repo_id, repo_type=repo_type, folder_path=folder, commit_message=message, delete_patterns=stale or None
    )
    info = api.repo_info(repo_id, repo_type=repo_type, files_metadata=True)
    remote = {s.rfilename: s.size for s in info.siblings}
    missing = sorted(p for p in expected if remote.get(p) != expected[p]["bytes"])
    # What the Hub holds, against the scanned bytes: LFS files by SHA-256, the others by git blob id.
    hashes, unmatched = {}, []
    for sibling in info.siblings:
        if sibling.rfilename not in expected:
            continue
        if sibling.lfs is not None:
            hashes[sibling.rfilename] = sibling.lfs.sha256
            same = sibling.lfs.sha256 == expected[sibling.rfilename]["sha256"]
        else:
            same = sibling.blob_id == _git_blob_id(os.path.join(folder, sibling.rfilename))
        if not same:
            unmatched.append(sibling.rfilename)
    return {
        "repo_id": repo_id,
        "repo_type": repo_type,
        "private": info.private,
        "hub_commit": commit.oid,
        "files": len(remote),
        "bytes": sum(remote.values()),
        "size_mismatches": missing,
        "hash_mismatches": unmatched,
        "lfs_sha256": hashes,
        "deleted": stale,
        "not_in_manifest": sorted(p for p in remote if p not in expected and p != ".gitattributes"),
        "hardware": api.get_space_runtime(repo_id).requested_hardware if repo_type == "space" else None,
    }


@app.function(image=hub_image, secrets=[hf_secret], cpu=1, memory=2048, timeout=1800)
def viewer_report(
    datasets: list[str], row_offsets: dict[str, list[int]], declared: dict[str, list[list[str]]]
) -> dict:
    """Each private dataset as the Hub's dataset viewer serves it: ``/is-valid``, ``/splits``, ``/size``, and per
    config and split ``/first-rows`` (columns and rows returned); for a dataset in ``row_offsets``, ``/rows`` of 100
    rows at each offset of its first config and split. Every config and split the card declares (``declared``) gets
    a ``/first-rows`` probe too, so a config ``/splits`` leaves out still gets a status. Waits up to 3 minutes a
    dataset for processing."""
    api = HfApi()
    headers = {"Authorization": f"Bearer {os.environ['HF_TOKEN']}"}
    viewer = "https://datasets-server.huggingface.co"
    report = {}
    with httpx.Client(base_url=viewer, headers=headers, timeout=120) as http:
        for dataset in datasets:
            if dataset.split("/")[0] != api.whoami()["name"]:
                raise RuntimeError(f"{dataset} is not under the token's own account")
            entry = {"private": api.repo_info(dataset, repo_type="dataset").private, "configs": {}}
            began = time.monotonic()
            while True:
                valid = http.get("/is-valid", params={"dataset": dataset})
                entry["is_valid"] = valid.json() if valid.status_code == 200 else f"HTTP {valid.status_code}"
                if valid.status_code == 200 and valid.json().get("viewer") or time.monotonic() - began > 180:
                    break
                time.sleep(30)
            while True:
                splits = http.get("/splits", params={"dataset": dataset})
                body = splits.json() if splits.status_code == 200 else {}
                if not body.get("pending") or time.monotonic() - began > 180:
                    break
                time.sleep(30)
            entry["splits_http"] = splits.status_code
            entry["splits_pending"] = body.get("pending", [])
            entry["splits_failed"] = body.get("failed", [])
            entry["splits_raw"] = splits.text[:2000]
            sizes = http.get("/size", params={"dataset": dataset})
            rows_by = {}
            if sizes.status_code == 200:
                for split in sizes.json()["size"].get("splits", []):
                    rows_by[(split["config"], split["split"])] = split.get("num_rows")
            listed = [
                (i["config"], i["split"])
                for i in (splits.json().get("splits", []) if splits.status_code == 200 else [])
            ]
            for config, split in listed + [
                tuple(pair) for pair in declared.get(dataset, []) if tuple(pair) not in listed
            ]:
                first = http.get("/first-rows", params={"dataset": dataset, "config": config, "split": split})
                body = first.json() if first.status_code == 200 else {}
                entry["configs"][f"{config}/{split}"] = {
                    "first_rows_http": first.status_code,
                    "columns": [feature["name"] for feature in body.get("features", [])],
                    "rows_returned": len(body.get("rows", [])),
                    "num_rows": rows_by.get((config, split)),
                    "in_splits": (config, split) in listed,
                    "error": None if first.status_code == 200 else first.text[:300],
                }
            if dataset in row_offsets and splits.status_code == 200 and splits.json().get("splits"):
                item = splits.json()["splits"][0]
                entry["rows_at_offsets"] = {}
                for offset in row_offsets[dataset]:
                    params = {"dataset": dataset, "config": item["config"], "split": item["split"]}
                    page = http.get("/rows", params={**params, "offset": offset, "length": 100})
                    entry["rows_at_offsets"][offset] = (
                        len(page.json().get("rows", [])) if page.status_code == 200 else f"HTTP {page.status_code}"
                    )
            report[dataset] = entry
    return report


def _own_private_space(api: HfApi, repo_id: str) -> None:
    if repo_id.split("/")[0] != api.whoami()["name"]:
        raise RuntimeError(f"{repo_id} is not under the token's own account")
    if not api.repo_info(repo_id, repo_type="space").private:
        raise RuntimeError(f"{repo_id} is public: refusing to change it in a private stage")


@app.function(image=hub_image, secrets=[hf_secret, demo_key], cpu=1, memory=2048, timeout=600)
def space_settings(repo_id: str, variables: dict[str, str], proxy_token: bool, hardware: str = "") -> dict:
    """Put ``variables`` into the Space's variables and, with ``proxy_token``, Modal's proxy token into its secrets,
    removing the secret of the server key the endpoint no longer takes; with ``hardware``, move the Space to that free
    kind. The Space restarts."""
    if hardware and hardware not in FREE_SPACE_HARDWARE:
        raise RuntimeError(f"Space hardware {hardware!r} is not free: pick one of {FREE_SPACE_HARDWARE}")
    api = HfApi()
    _own_private_space(api, repo_id)
    secrets = []
    if proxy_token:
        proxy = os.environ.get("DEMO_PROXY_TOKEN")
        if not proxy:
            raise RuntimeError("no proxy token here: launch with DEMO_PROXY_TOKEN_FILE set")
        api.add_space_secret(
            repo_id, "DEMO_PROXY_TOKEN", proxy, description="Modal proxy token of the demo's model server"
        )
        secrets.append("DEMO_PROXY_TOKEN")
        try:
            api.delete_space_secret(repo_id, "DEMO_ENDPOINT_TOKEN")
        except HfHubHTTPError as error:
            if error.response is None or error.response.status_code != 404:
                raise
    for name, value in variables.items():
        api.add_space_variable(repo_id, name, value)
    if hardware and api.get_space_runtime(repo_id).requested_hardware != hardware:
        api.request_space_hardware(repo_id, hardware)
    runtime = api.get_space_runtime(repo_id)
    return {
        "secrets": secrets,
        "variables": variables,
        "space_stage": runtime.stage,
        "hardware": runtime.hardware,
        "requested_hardware": runtime.requested_hardware,
    }


def _wait_running(api: HfApi, repo_id: str, began: float) -> str:
    while (stage := api.get_space_runtime(repo_id).stage) != "RUNNING":
        if stage in ("BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR") or time.monotonic() - began > 1800:
            return stage
        time.sleep(2)
    return stage


@app.function(image=hub_image, secrets=[hf_secret], cpu=1, memory=2048, timeout=7200)
def check_space(
    repo_id: str, live_runs: list[list], recorded_expected: dict[str, dict[str, list[bool]]], restart: bool
) -> dict:
    """With ``restart``, restart the Space and time it until it runs again; else wait until it runs. Then open every
    recorded task through its API as a visitor does, group first (``recorded_expected``: group, then task key, then
    the verified success of base and released), and play ``live_runs`` ([skin, kind, offset] each) one after another,
    timing each run and its first answer (the first update that shows a model turn). ``page`` lists the tabs, the
    first line of the page and the number of images, read from the Space's Gradio config."""
    api = HfApi()
    _own_private_space(api, repo_id)
    began = time.monotonic()
    if restart:
        api.restart_space(repo_id)
        while api.get_space_runtime(repo_id).stage == "RUNNING" and time.monotonic() - began < 120:
            time.sleep(1)
    stage = _wait_running(api, repo_id, began)
    wake_s = round(time.monotonic() - began, 1)
    if stage != "RUNNING":
        return {"space_stage": stage, "waited_s": wake_s}
    client = Client(repo_id, token=os.environ["HF_TOKEN"], verbose=False)
    sha = api.space_info(repo_id).sha
    components = client.config["components"]
    first_text = next((c["props"].get("value") or "" for c in components if c.get("type") == "markdown"), "")
    page = {
        "tabs": [c["props"].get("label") for c in components if c.get("type") in ("tab", "tabitem")],
        "first_markdown_line": first_text.splitlines()[0] if first_text else "",
        "images": sum(c.get("type") == "image" for c in components),
    }
    recorded = {"tasks": 0, "matching": 0, "empty_transcripts": 0, "mismatches": []}
    for group, tasks in recorded_expected.items():
        client.predict(group, api_name="/pick_group")
        for key, expected in tasks.items():
            recorded["tasks"] += 1
            out = client.predict(key, api_name="/show_recorded")
            shown = ["Verified success: yes" in out[1], "Verified success: yes" in out[3]]
            recorded["empty_transcripts"] += sum(not out[i].strip() or "No turn yet" in out[i] for i in (2, 4))
            if shown == expected:
                recorded["matching"] += 1
            else:
                recorded["mismatches"].append(key)
    live = []
    for skin, kind, offset in live_runs:
        began_run = time.monotonic()
        job = client.submit(skin, kind, offset, api_name="/live")
        first_answer = None
        for update in job:
            if first_answer is None and any(mark in update[3] + update[5] for mark in ("**call**", "**model**")):
                first_answer = round(time.monotonic() - began_run, 1)
        out = job.result()
        waiting = [update[0] for update in job.outputs() if "Starting the GPU server" in update[0]]
        live.append(
            {
                "run": [skin, kind, offset],
                "seconds": round(time.monotonic() - began_run, 1),
                "first_answer_s": first_answer,
                "first_wait_status": waiting[0] if waiting else None,
                "last_wait_status": waiting[-1] if waiting else None,
                "status": out[0],
                "base": " | ".join(out[2].splitlines()[:2]),
                "released": " | ".join(out[4].splitlines()[:2]),
                "record": out[7] if len(out) > 7 else None,
            }
        )
    return {
        "space_stage": "RUNNING",
        "wake_s": wake_s if restart else None,
        "space_sha": sha,
        "page": page,
        "recorded": recorded,
        "live": live,
    }


@app.function(image=hub_image, secrets=[demo_key], cpu=2, memory=4096, timeout=7200)
def run_with_proxy_token(command: str) -> dict:
    """One command on the uploaded checkout with Modal's proxy token in ``DEMO_PROXY_TOKEN``; no Hub token."""
    _install_checkout()
    started = time.monotonic()
    done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=7000, cwd="/workspace")
    return {
        "returncode": done.returncode,
        "seconds": round(time.monotonic() - started, 1),
        "stdout": done.stdout,
        "stderr": done.stderr,
    }


def _record(kind: str, started: datetime.datetime, extra: dict, stage: str) -> str:
    """Append the launch's line to the run log; returns the run id."""
    ended = datetime.datetime.now(datetime.UTC)
    run_id = f"{stage}-{kind}-{started.strftime('%Y%m%dT%H%M%SZ')}"
    line = {
        "run_id": run_id,
        "stage": stage,
        "kind": kind,
        "commit": COMMIT,
        "command": "MODAL_PROFILE=halo TZ=KST-9 modal " + shlex.join(sys.argv[1:]),
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "gpu": None,
        "started_utc": started.isoformat(timespec="seconds"),
        "ended_utc": ended.isoformat(timespec="seconds"),
        "wall_seconds": round((ended - started).total_seconds(), 1),
        "cost_usd": None,
        **extra,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    return run_id


def _write(run_id: str, name: str, text: str) -> None:
    path = os.path.join("competition", "runs", run_id, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


@app.local_entrypoint()
def inventory(prefixes: str, stage: str) -> None:
    """List the bucket under the comma-separated ``prefixes``; the listing goes into the run's folder."""
    started = datetime.datetime.now(datetime.UTC)
    listed = list_bucket.remote(prefixes.split(","))
    run_id = _record("hub-inventory", started, {"prefixes": prefixes.split(","), "files": len(listed)}, stage)
    _write(run_id, "listing.json", json.dumps(listed, indent=1) + "\n")
    print(f"{len(listed)} files, {sum(f['bytes'] for f in listed) / 1e6:.1f} MB; listing in competition/runs/{run_id}")


@app.local_entrypoint()
def fetch(pairs: str, stage: str) -> None:
    """Copy bucket paths to the Volume: ``pairs`` is ``<bucket path>=<Volume path>`` items joined by commas."""
    started = datetime.datetime.now(datetime.UTC)
    parsed = [item.split("=", 1) for item in pairs.split(",")]
    copied = copy_from_bucket.remote(parsed)
    total = sum(f["bytes"] for f in copied)
    run_id = _record("hub-fetch", started, {"pairs": parsed, "files": len(copied), "bytes": total}, stage)
    _write(run_id, "copied.json", json.dumps(copied, indent=1) + "\n")
    print(f"{len(copied)} files, {total / 1e6:.1f} MB copied; listing in competition/runs/{run_id}")


@app.local_entrypoint()
def store(pairs: str, stage: str) -> None:
    """Copy Volume folders to the private bucket: ``pairs`` is ``<Volume folder>=<bucket path>`` items joined by commas."""
    started = datetime.datetime.now(datetime.UTC)
    parsed = [item.split("=", 1) for item in pairs.split(",")]
    listed = copy_to_bucket.remote(parsed)
    total = sum(f["bytes"] for f in listed)
    run_id = _record("hub-store", started, {"pairs": parsed, "files": len(listed), "bytes": total}, stage)
    _write(run_id, "listing.json", json.dumps(listed, indent=1) + "\n")
    print(f"{len(listed)} files, {total / 1e6:.1f} MB in the bucket; listing in competition/runs/{run_id}")


@app.local_entrypoint()
def build(command: str, label: str, stage: str) -> None:
    """Run ``command`` on the checkout with the Volume mounted; its output goes into the run's folder."""
    started = datetime.datetime.now(datetime.UTC)
    result = run_command.remote(command)
    run_id = _record(f"hub-{label}", started, {"returncode": result["returncode"]}, stage)
    _write(run_id, "job.log", f"$ {result['command']}\n{result['output']}\nexit {result['returncode']}\n")
    print(f"[{result['returncode']}] {result['seconds']} s\n" + "\n".join(result["output"].strip().splitlines()[-25:]))


@app.local_entrypoint()
def publish(
    repo: str,
    repo_type: str,
    folder: str,
    manifest: str,
    stage: str,
    hardware: str = "cpu-basic",
    replace_public: bool = False,
) -> None:
    """Upload a staged folder whose scan manifest is committed at ``manifest`` (a path in the checkout).
    ``--replace-public`` replaces the files of a public repo in ``REPLACEABLE_PUBLIC``; see ``upload_folder``."""
    reject_public_replace(repo, replace_public)
    with open(manifest, encoding="utf-8") as handle:
        spec = json.load(handle)
    if spec.get("scan", {}).get("findings") != 0:
        raise SystemExit(f"{manifest} records scan findings: fix them before publishing")
    started = datetime.datetime.now(datetime.UTC)
    message = f"Stage {stage}: {repo} from toolworlds commit {COMMIT[:8]}"
    result = upload_folder.remote(repo, repo_type, folder, spec, message, hardware, replace_public)
    _record("hub-publish", started, {"manifest": manifest, "replace_public": replace_public, **result}, stage)
    print(json.dumps(result, indent=1))


@app.local_entrypoint()
def publish_trajectories(repo: str, folder: str, summary: str, stage: str, replace_public: bool = False) -> None:
    """Upload the trajectory archive and its card from ``folder`` in one commit, when the archive matches its committed
    record ``summary`` and the card matches the committed ``competition/hub/<name>/README.md`` byte for byte.
    ``--replace-public`` replaces them in the public trajectories repo (the final repack); see ``upload_folder``."""
    with open(summary, encoding="utf-8") as handle:
        archive = json.load(handle)["archive"]
    with open(f"competition/hub/{repo.split('/')[1]}/README.md", "rb") as handle:
        card = handle.read()
    files = {
        archive["name"]: {"bytes": archive["bytes"], "sha256": archive["sha256"]},
        "README.md": {"bytes": len(card), "sha256": hashlib.sha256(card).hexdigest()},
    }
    started = datetime.datetime.now(datetime.UTC)
    message = f"Stage {stage}: {repo} from toolworlds commit {COMMIT[:8]}"
    result = upload_folder.remote(repo, "dataset", folder, {"files": files}, message, replace_public=replace_public)
    _record(
        "hub-publish-trajectories", started, {"summary": summary, "replace_public": replace_public, **result}, stage
    )
    print(json.dumps(result, indent=1))


@app.function(image=hub_image, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def make_public_repo(repo_id: str, spec: dict) -> dict:
    """Make ``repo_id`` public when its files on the Hub equal ``spec`` (``compare_repo``); refuses a repo outside
    ``HUB_REPOS`` and one whose files differ, and reads the visibility back."""
    if repo_id not in {f"{OWNER}/{name}" for name in HUB_REPOS}:
        raise RuntimeError(f"{repo_id} is not one of the entry's six repos: refusing to make it public")
    api = HfApi()
    before = compare_repo(api, repo_id, spec)
    if not before["exists"] or before["problems"]:
        raise RuntimeError(f"{repo_id} differs from its committed manifest, left as it is: {before.get('problems')}")
    api.update_repo_settings(repo_id, private=False, repo_type=spec["type"])
    after = api.repo_info(repo_id, repo_type=spec["type"])
    return {
        "repo_id": repo_id,
        "repo_type": spec["type"],
        "files": before["files"],
        "problems": before["problems"],
        "hub_commit": before["sha"],
        "private_before": before["private"],
        "private_after": after.private,
        "hub_commit_after": after.sha,
    }


@app.local_entrypoint()
def make_public(repo: str, stage: str) -> None:
    """Make one of the six repos public (``make_public_repo``) after comparing its files with the committed manifest."""
    expected = expected_hub()
    if repo not in expected:
        raise SystemExit(f"{repo} is not one of {sorted(expected)}")
    started = datetime.datetime.now(datetime.UTC)
    result = make_public_repo.remote(repo, expected[repo])
    _record("hub-make-public", started, result, stage)
    print(json.dumps(result, indent=1))


@app.local_entrypoint()
def space_secret(repo: str, variables: str, stage: str, proxy_token: bool = True, hardware: str = "") -> None:
    """Set the JSON object ``variables`` as the Space's variables and, unless ``--no-proxy-token``, Modal's proxy token
    as its secret (``DEMO_PROXY_TOKEN_FILE`` names the local file); ``--hardware`` moves the Space to a free kind."""
    started = datetime.datetime.now(datetime.UTC)
    result = space_settings.remote(repo, json.loads(variables), proxy_token, hardware)
    _record("hub-space-settings", started, {"repo_id": repo, **result}, stage)
    print(json.dumps(result, indent=1))


@app.local_entrypoint()
def space_check(repo: str, runs: str, stage: str, restart: bool = False) -> None:
    """Test the running Space through its API: every recorded task against the committed ``recorded.json``, then the
    live runs ``runs`` (a JSON list of [skin, kind, offset]); with ``--restart``, restart it first and time the wake.
    The run records go to the run's ``check.json``; the run log gets the rest."""
    with open("competition/space/recorded.json", encoding="utf-8") as handle:
        saved = json.load(handle)
    success = {(e["id"], e["set"], e["model"]): bool(e["verdict"]["verified_success"]) for e in saved["episodes"]}
    expected = {}
    for t in saved["tasks"]:
        pair = [success[(t["id"], t["set"], "base")], success[(t["id"], t["set"], "released")]]
        expected.setdefault(f"{t['set']}: {t['kind']}", {})[f"{t['id']}|{t['set']}"] = pair
    started = datetime.datetime.now(datetime.UTC)
    result = check_space.remote(repo, json.loads(runs), expected, restart)
    summary = {**result, "live": [{k: v for k, v in run.items() if k != "record"} for run in result.get("live", [])]}
    run_id = _record("hub-space-check", started, {"repo_id": repo, **summary}, stage)
    _write(run_id, "check.json", json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


@app.local_entrypoint()
def modal_runs(endpoint: str, runs: str, stage: str) -> None:
    """Play the live tasks ``runs`` (a JSON list of [skin, kind, offset]) with both models straight against the Modal
    endpoint, as the Space's Modal backend does (``play_live_modal``); the records go to the run's ``records.json``."""
    started = datetime.datetime.now(datetime.UTC)
    command = shlex.join(
        ["python", "-m", "scripts.environments.hub.play_live_modal", "--endpoint", endpoint, "--runs", runs]
    )
    result = run_with_proxy_token.remote(command)
    output = result["stdout"]
    marker = output.rfind("RECORDS")
    records = json.JSONDecoder().raw_decode(output[marker + len("RECORDS") :])[0] if marker >= 0 else None
    extra = {"returncode": result["returncode"], "seconds": result["seconds"]}
    if records:
        extra |= {"cold_start_s": records["cold_start_s"], "runs": len(records["runs"])}
    run_id = _record("demo-modal-runs", started, extra, stage)
    _write(run_id, "job.log", (output[:marker] if marker >= 0 else output) + result["stderr"])
    if records:
        _write(run_id, "records.json", json.dumps(records, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(extra), "\n".join(result["stderr"].strip().splitlines()[-12:]))


@app.local_entrypoint()
def viewer_check(datasets: str, stage: str, row_offsets: str = "{}") -> None:
    """The dataset viewer's view of each comma-separated dataset (``viewer_report``); the report goes into the run's
    folder."""
    declared = {}
    for dataset in datasets.split(","):
        card = f"competition/hub/{dataset.split('/')[1]}/README.md"
        config = None
        with open(card, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("- config_name:"):
                    config = line.split(":", 1)[1].strip()
                elif line.strip().startswith("- split:") and config:
                    declared.setdefault(dataset, []).append([config, line.split(":", 1)[1].strip()])
    started = datetime.datetime.now(datetime.UTC)
    report = viewer_report.remote(datasets.split(","), json.loads(row_offsets), declared)
    run_id = _record("hub-viewer-check", started, {"datasets": datasets.split(",")}, stage)
    _write(run_id, "viewer.json", json.dumps(report, indent=1) + "\n")
    for dataset, entry in report.items():
        print(dataset, entry["is_valid"], "splits HTTP", entry["splits_http"], entry.get("rows_at_offsets", ""))
        print("  pending:", entry["splits_pending"], "failed:", json.dumps(entry["splits_failed"])[:600])
        for name, config in entry["configs"].items():
            print(
                f"  {name}: HTTP {config['first_rows_http']}, in /splits {config['in_splits']}, {config['num_rows']} "
                f"rows, {config['columns']} {(config['error'] or '')[:160]}"
            )


@app.function(image=hub_image, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def moved_files_report(repo_id: str, rows: list[dict]) -> dict:
    """Download ``runs/`` of the dataset ``repo_id`` at its current commit and compare each row of ``MOVED.md`` with the
    file at its path below ``runs/``, by bytes and SHA-256."""
    revision = HfApi().repo_info(repo_id, repo_type="dataset").sha
    folder = snapshot_download(
        repo_id, repo_type="dataset", revision=revision, allow_patterns="runs/**", local_dir=tempfile.mkdtemp()
    )
    held = _folder_files(os.path.join(folder, "runs"))
    listed = {row["path"].removeprefix(RUNS): {"bytes": row["bytes"], "sha256": row["sha256"]} for row in rows}
    return {
        "repo_id": repo_id,
        "hub_commit": revision,
        "rows": len(listed),
        "files_in_runs": len(held),
        "bytes_in_runs": sum(f["bytes"] for f in held.values()),
        "same": sum(held.get(path) == want for path, want in listed.items()),
        "missing": sorted(path for path in listed if path not in held),
        "differ": sorted(path for path, want in listed.items() if path in held and held[path] != want),
        "not_listed": sorted(path for path in held if path not in listed),
    }


@app.local_entrypoint()
def moved_check(stage: str) -> None:
    """Every file ``MOVED.md`` lists at ``HEAD`` against its copy in the evidence dataset (``moved_files_report``)."""
    _, rows = moved_rows("HEAD")
    started = datetime.datetime.now(datetime.UTC)
    report = moved_files_report.remote(EVIDENCE, rows)
    summary = {k: v if isinstance(v, str | int) else len(v) for k, v in report.items()}
    run_id = _record("hub-moved-check", started, summary, stage)
    _write(run_id, "moved-check.json", json.dumps(report, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


@app.function(image=hub_image, secrets=[hf_secret], cpu=1, memory=2048, timeout=600)
def space_logs(repo_id: str, lines: int) -> dict:
    """The Space's runtime stage and error message, and the last ``lines`` lines of its build and run logs."""
    api = HfApi()
    _own_private_space(api, repo_id)
    runtime = api.get_space_runtime(repo_id)
    headers = {"Authorization": f"Bearer {os.environ['HF_TOKEN']}"}
    logs = {}
    for kind in ("build", "run"):
        texts = []
        url = f"https://huggingface.co/api/spaces/{repo_id}/logs/{kind}"
        try:
            with httpx.stream("GET", url, headers=headers, timeout=httpx.Timeout(20, read=10)) as stream:
                for line in stream.iter_lines():
                    if line.startswith("data: "):
                        texts.append(json.loads(line[6:]).get("data", "").rstrip())
        except httpx.ReadTimeout:
            pass
        logs[kind] = texts[-lines:]
    return {
        "space_stage": runtime.stage,
        "hardware": runtime.hardware,
        "error": runtime.raw.get("errorMessage"),
        **logs,
    }


@app.local_entrypoint()
def space_status(repo: str, stage: str, lines: int = 40) -> None:
    """The Space's stage, error message and log tails; the result goes into the run's folder."""
    started = datetime.datetime.now(datetime.UTC)
    result = space_logs.remote(repo, lines)
    run_id = _record("hub-space-status", started, {"repo_id": repo, "space_stage": result["space_stage"]}, stage)
    _write(run_id, "status.json", json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print(result["space_stage"], result["hardware"], "\n", result["error"], "\nRUN LOG:\n" + "\n".join(result["run"]))


# The one repo stage 11b may delete: the ZeroGPU trial Space, once the main Space has passed its tests on ZeroGPU.
DELETABLE_REPOS = ("chanjoongx/toolworlds-demo-zgpu",)


@app.function(image=hub_image, secrets=[hf_secret], cpu=1, memory=2048, timeout=600)
def delete_space(repo_id: str) -> dict:
    """Delete the private Space ``repo_id`` if it is in ``DELETABLE_REPOS``; returns its last commit and what the Hub
    answers afterwards."""
    if repo_id not in DELETABLE_REPOS:
        raise SystemExit(f"{repo_id} is not in DELETABLE_REPOS; refusing to delete it")
    api = HfApi()
    _own_private_space(api, repo_id)
    sha = api.space_info(repo_id).sha
    api.delete_repo(repo_id, repo_type="space")
    return {"deleted_sha": sha, "exists_after": api.repo_exists(repo_id, repo_type="space")}


@app.local_entrypoint()
def space_delete(repo: str, stage: str) -> None:
    started = datetime.datetime.now(datetime.UTC)
    result = delete_space.remote(repo)
    _record("hub-space-delete", started, {"repo_id": repo, **result}, stage)
    print(json.dumps(result))
