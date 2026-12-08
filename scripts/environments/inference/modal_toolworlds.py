"""Run the toolworlds checks and evals on Modal from a clean checkout at the pushed tip of its branch.

The checkout's tracked files go up as one archive (no ``.git``, no ``.env``, no ``.venv``) and replace the image's
``/workspace``, so the Halo under test is the branch's. ``tests`` runs the CPU tests, ruff and the convention tests in
Halo's training image. ``smoke`` serves the model with vLLM on one H100 and runs the eval command twice with the same
seed from a CPU client; ``evals`` runs the eval jobs of a committed plan file against one server and keeps their
episodes on the Volume. Each launch appends a line to ``competition/runs/runs.jsonl`` and writes its logs beside it.

    MODAL_PROFILE=halo modal run -m scripts.environments.inference.modal_toolworlds::tests --stage <stage>
    MODAL_PROFILE=halo TOOLWORLDS_COMMIT=<pushed commit> modal run -m ...::tests --stage <stage> --steps 3,4
    MODAL_PROFILE=halo modal run -m scripts.environments.inference.modal_toolworlds::vllm_probe --stage <stage>
    MODAL_PROFILE=halo modal run -m scripts.environments.inference.modal_toolworlds::smoke --stage <stage> --seed 0
    MODAL_PROFILE=halo modal run -m ...::evals --plan <plan.json> --stage <the plan's stage>
    MODAL_PROFILE=halo TOOLWORLDS_ADAPTER=/mnt/halo/adapters/<run>/<checkpoint> modal run -m ...::evals --plan ... --stage ...
    MODAL_PROFILE=halo TOOLWORLDS_ADAPTER_REPO=<owner/name> TOOLWORLDS_ENV_FILE=<path of .env> modal run -m ...::evals ...

Every entrypoint takes ``--stage``, without a default, so a run id never carries another stage's label.
"""

import datetime
import glob
import hashlib
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

import modal
from huggingface_hub import HfApi

HALO_IMAGE = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
VLLM_IMAGE = "public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0"
MODEL = "Qwen/Qwen3-4B-Instruct-2507"
SERVED_NAME = "policy"
PORT = 8000
# The eval's vLLM launch: the training server's flags without the weight transfer, and a context that holds 12 turns.
VLLM_SERVE = [
    "vllm", "serve", MODEL,
    "--served-model-name", SERVED_NAME,
    "--host", "0.0.0.0",
    "--port", str(PORT),
    "--dtype", "auto",
    "--enable-auto-tool-choice",
    "--tool-call-parser", "hermes",
    "--enable-prefix-caching",
    "--return-tokens-as-token-ids",
    "--logprobs-mode", "processed_logprobs",
    "--max-model-len", "32768",
]  # fmt: skip
# Every eval server logs each request's sampling parameters (not its text), so the per-episode seed can be seen arriving.
REQUEST_LOG_FLAGS = ["--enable-log-requests", "--max-log-len", "0"]
# With TOOLWORLDS_ADAPTER=<adapter directory on the Volume> the server adds that adapter as ``policy`` and the base model
# answers as ``base``; the eval command is unchanged. With TOOLWORLDS_ADAPTER_REPO=<Hub id> instead, ``evals`` downloads
# the adapter inside the run with the reproduce steps' ``hf download`` into a new Volume folder, and checks every file
# against the repo's committed scan manifest before the server starts.
BASE_NAME = "base"
MOUNT = "/mnt/halo"
ADAPTER = os.environ.get("TOOLWORLDS_ADAPTER", "")
ADAPTER_REPO = os.environ.get("TOOLWORLDS_ADAPTER_REPO", "")
if modal.is_local() and ADAPTER_REPO:
    if ADAPTER:
        raise SystemExit("set TOOLWORLDS_ADAPTER or TOOLWORLDS_ADAPTER_REPO, not both")
    ADAPTER = f"{MOUNT}/hub-adapters/{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%SZ}/adapter"
# "!" keeps Modal from moving the request to another card, so every eval of a plan runs on the card it names: an H100
# unless TOOLWORLDS_GPU names another (H200, which takes no "!", measures the eval on the training command's card).
GPU = os.environ.get("TOOLWORLDS_GPU", "H100!")
TIMEOUT = 3600
CHECKOUT_ARCHIVE = "/opt/toolworlds/checkout.tar.gz"
RUN_LOG = "competition/runs/runs.jsonl"
BRANCH = "work"

app = modal.App("toolworlds")
volume = modal.Volume.from_name("halo-toolworlds", create_if_missing=True, version=2)


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def _require_pushed_clean_checkout() -> str:
    """The launcher's own commit: refuses a modified tracked file, or a ``HEAD`` that is not ``origin/<branch>``."""
    if _git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("tracked files are modified: commit and push before launching on Modal")
    head, pushed = _git("rev-parse", "HEAD"), _git("rev-parse", f"origin/{BRANCH}")
    if head != pushed:
        raise SystemExit(f"HEAD {head[:12]} is not origin/{BRANCH} {pushed[:12]}: push before launching on Modal")
    return head


def _require_pushed_commit(name: str) -> str:
    """The full id of commit ``name``: refuses one that ``origin/<branch>`` does not contain, since only a pushed
    commit is on record."""
    found = subprocess.run(["git", "rev-parse", "--verify", f"{name}^{{commit}}"], capture_output=True, text=True)
    commit = found.stdout.strip()
    in_branch = ["git", "merge-base", "--is-ancestor", commit, f"origin/{BRANCH}"]
    if found.returncode or subprocess.run(in_branch, check=False).returncode:
        raise SystemExit(f"TOOLWORLDS_COMMIT={name} is not a commit of origin/{BRANCH}: push it, or name one that is")
    return commit


def _checkout_archive(commit: str) -> str:
    path = os.path.join(tempfile.mkdtemp(prefix="toolworlds-"), "checkout.tar.gz")
    subprocess.run(["git", "archive", "--format=tar.gz", "-o", path, commit], check=True)
    with tarfile.open(path) as archive:
        names = archive.getnames()
    excluded = [n for n in names if n == ".env" or n.startswith((".git/", ".venv/")) or n.endswith("/.env")]
    if excluded:
        raise SystemExit(f"the archive holds files that must stay local: {excluded[:5]}")
    return path


def _env_file_value(name: str) -> str:
    """One value from the checkout's ``.env``, or from the file TOOLWORLDS_ENV_FILE names (a clean clone has no
    ``.env``); never printed."""
    with open(os.environ.get("TOOLWORLDS_ENV_FILE", ".env"), encoding="utf-8") as handle:
        for line in handle:
            key, _, value = line.strip().partition("=")
            if key == name and value:
                return value.strip().strip('"').strip("'")
    raise SystemExit(f"{name} is empty or missing in .env")


if modal.is_local():
    LAUNCHER_COMMIT = _require_pushed_clean_checkout()
    # TOOLWORLDS_COMMIT=<pushed commit> packs that commit instead of HEAD, such as Halo's own tip under ``tests``.
    COMMIT = _require_pushed_commit(os.environ.get("TOOLWORLDS_COMMIT") or LAUNCHER_COMMIT)
    _ARCHIVE = _checkout_archive(COMMIT)
    hf_secret = modal.Secret.from_dict({"HF_TOKEN": _env_file_value("HF_TOKEN")})
    # Made at launch and handed only to the server and the client: the server's address is public.
    server_key = modal.Secret.from_dict({"VLLM_API_KEY": secrets.token_urlsafe(32)})
else:
    COMMIT, _ARCHIVE = os.environ.get("TOOLWORLDS_COMMIT", ""), None
    hf_secret = server_key = modal.Secret.from_dict({})

halo_image = (
    modal.Image.from_registry(HALO_IMAGE)
    .entrypoint([])
    .env(
        {
            "PYTHONPATH": "/workspace",
            "HF_HOME": f"{MOUNT}/hf",
            "TOOLWORLDS_COMMIT": COMMIT,
            "TOOLWORLDS_ADAPTER": ADAPTER,
        }
    )
)
if _ARCHIVE is not None:
    halo_image = halo_image.add_local_file(_ARCHIVE, CHECKOUT_ARCHIVE)
# The vLLM image's PYTHONPATH puts its patches' sitecustomize ahead of the one Modal's runtime adds its packages with, and
# it has python3 but no python. Modal's runtime gets a bare python and an empty PYTHONPATH; the server gets the image's
# PYTHONPATH back, saved at build time, so the patches load as they do in Halo's compose launch.
VLLM_PYTHONPATH_FILE = "/opt/toolworlds/vllm_pythonpath"
vllm_image = (
    modal.Image.from_registry(VLLM_IMAGE)
    .entrypoint([])
    .run_commands(
        'command -v python || ln -s "$(command -v python3)" /usr/local/bin/python',
        f'mkdir -p /opt/toolworlds && printf %s "$PYTHONPATH" > {VLLM_PYTHONPATH_FILE}',
    )
    .env({"HF_HOME": f"{MOUNT}/hf", "PYTHONPATH": "", "TOOLWORLDS_ADAPTER": ADAPTER})
)


def _vllm_env() -> dict[str, str]:
    with open(VLLM_PYTHONPATH_FILE, encoding="utf-8") as handle:
        return {**os.environ, "PYTHONPATH": handle.read()}


def _adapter_config(adapter: str) -> dict:
    with open(os.path.join(adapter, "adapter_config.json"), encoding="utf-8") as handle:
        return json.load(handle)


def _vllm_command(adapter: str, rank: int | None) -> list[str]:
    """The eval server's launch: the model as ``policy``; with an adapter, the base as ``base`` and the adapter, of
    LoRA rank ``rank``, as ``policy``."""
    if not adapter:
        return [*VLLM_SERVE, *REQUEST_LOG_FLAGS]
    named = [BASE_NAME if arg == SERVED_NAME else arg for arg in VLLM_SERVE]
    lora = ["--enable-lora", "--max-lora-rank", str(rank), "--lora-modules", f"{SERVED_NAME}={adapter}"]
    return [*named, *lora, *REQUEST_LOG_FLAGS]


def _install_checkout() -> None:
    """Replace the image's ``/workspace`` with the uploaded checkout."""
    for entry in os.listdir("/workspace"):
        path = os.path.join("/workspace", entry)
        shutil.rmtree(path) if os.path.isdir(path) and not os.path.islink(path) else os.remove(path)
    with tarfile.open(CHECKOUT_ARCHIVE) as archive:
        archive.extractall("/workspace", filter="data")
    os.chdir("/workspace")


def _run(command: str, timeout: int = 1800) -> dict:
    started = time.monotonic()
    try:
        done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout, cwd="/workspace")
        code, output = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired as exc:
        code, output = -1, f"{exc.stdout or ''}{exc.stderr or ''}\nTIMEOUT after {timeout} s"
    return {"command": command, "returncode": code, "seconds": round(time.monotonic() - started, 1), "output": output}


# Eight pytest workers where the image holds pytest-xdist.
_XDIST = "$(python -c 'import xdist' 2>/dev/null && echo '-n 8')"


CPU_TIER_GROUPS = (
    "tests/cpu/parallelism/test_[a-e]*.py",
    "tests/cpu/parallelism/test_f*.py",
    "tests/cpu/parallelism/test_[g-z]*.py",
    "tests/cpu/grpo",
    "tests/cpu/trainers tests/cpu/rewards tests/cpu/diagnostics tests/cpu/test_*.py",
    "tests/cpu/checkpoint",
    "tests/cpu/data",
    "tests/cpu/config",
    "tests/cpu/models tests/cpu/model_loading",
    "tests/cpu/conventions tests/cpu/environments tests/cpu/toolworlds",
    "tests/cpu/peft tests/cpu/kernels tests/cpu/weight_sync tests/cpu/callbacks tests/cpu/runtime tests/cpu/optimizers "
    "tests/cpu/benchmarks tests/cpu/inference",
)


def _uncovered_cpu_tests() -> list[str]:
    """The CPU test files that no group of ``CPU_TIER_GROUPS`` reaches, as folders or as globs of files."""
    reached = set()
    for part in (part for group in CPU_TIER_GROUPS for part in group.split()):
        for match in glob.glob(part):
            found = glob.glob(f"{match}/**/test_*.py", recursive=True) if os.path.isdir(match) else [match]
            reached |= {os.path.normpath(path) for path in found}
    every = {os.path.normpath(path) for path in glob.glob("tests/cpu/**/test_*.py", recursive=True)}
    return sorted(every - reached)


TEST_COMMANDS = (
    "python -c 'import halo, sys; print(halo.__file__, sys.version.split()[0])' && ruff --version && ruff check . "
    "&& ruff format --check .",
    "python -m pytest -p no:cacheprovider -q -m cpu tests/cpu/toolworlds",
    "python -m pytest -p no:cacheprovider -q -m cpu tests/cpu/environments/test_toolworlds_chat_episode.py "
    "tests/cpu/environments/test_toolworlds_environment.py",
    f"python -m pytest -p no:cacheprovider -q -m cpu -rfE {_XDIST} tests/cpu/conventions",
    f"python -m pytest -p no:cacheprovider -q -m cpu -rfE {_XDIST} tests/cpu/environments",
    # The whole CPU tier, as the Makefile's test-cpu runs it, in groups (one container each): in one 8-CPU container it
    # outlasts the container's hour. _uncovered_cpu_tests keeps every test file in a group.
    *(f"python -m pytest -p no:cacheprovider -q -m cpu -rfE {_XDIST} {group}" for group in CPU_TIER_GROUPS),
)


@app.function(image=halo_image, cpu=8, memory=16384, timeout=TIMEOUT)
def run_test(command: str) -> dict:
    """One test command in a container of its own, on the uploaded checkout. A Modal container's ephemeral port range
    starts at 16000, below the tests' port pool (``tests/common/ports.py``), so it is set to the Linux default first."""
    _install_checkout()
    with open("/proc/sys/net/ipv4/ip_local_port_range", "w", encoding="utf-8") as handle:
        handle.write("32768 60999\n")
    return _run(command, timeout=TIMEOUT - 120)


@app.function(image=vllm_image, cpu=2, memory=8192, timeout=900)
def probe_vllm_image() -> list[dict]:
    """The engine build, the interpreter and the serve options the launch relies on, read from the installed source:
    the CLI needs a GPU to start."""
    env = _vllm_env()
    vllm = '$(dirname "$(/usr/bin/python3 -c \'import importlib.util as u; print(u.find_spec("vllm").origin)\')")'
    return [
        _run_plain('echo "PATH=$PATH PYTHONPATH=$PYTHONPATH"; ls -l /usr/bin/python3 /usr/local/bin/python', env),
        _run_plain("ls -d /usr/local/lib/python3.12/dist-packages/vllm-*.dist-info", env),
        _run_plain(
            f"grep -rhoE 'enable.log.requests|max.log.len|VLLM_API_KEY|logprobs.mode|return.tokens.as.token.ids' "
            f"{vllm}/engine/arg_utils.py {vllm}/entrypoints | sort | uniq -c",
            env,
        ),
        _run_plain(f"grep -rnE 'Default sampling parameters|generation_config: str = ' {vllm} | head -5", env),
    ]


def _run_plain(command: str, env: dict[str, str] | None = None) -> dict:
    done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=600, env=env)
    return {"command": command, "returncode": done.returncode, "output": done.stdout + done.stderr}


@app.function(image=halo_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=4, memory=8192, timeout=1800)
def fetch_model() -> dict:
    """Put the model into the Volume's Hub cache, so the server loads it from there."""
    started = time.monotonic()
    done = _run_plain(
        f"python -c \"from huggingface_hub import snapshot_download; print(snapshot_download('{MODEL}'))\""
    )
    volume.commit()
    return {**done, "seconds": round(time.monotonic() - started, 1)}


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@app.function(image=halo_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=4, memory=8192, timeout=1800)
def fetch_adapter(repo: str, folder: str) -> dict:
    """Download ``repo`` with the reproduce steps' ``hf download <repo> --local-dir <name>``, run in the parent of
    ``folder`` on the Volume, and return the SHA-256 of every file it wrote (its own ``.cache`` left out)."""
    parent, name = os.path.split(folder)
    os.makedirs(parent, exist_ok=True)
    started = time.monotonic()
    done = _run_plain(f"cd {shlex.quote(parent)} && hf download {shlex.quote(repo)} --local-dir {shlex.quote(name)}")
    seconds = round(time.monotonic() - started, 1)
    hashes = {}
    for root, dirs, files in os.walk(folder):
        dirs[:] = [entry for entry in dirs if entry != ".cache"]
        for file in files:
            path = os.path.join(root, file)
            hashes[os.path.relpath(path, folder).replace(os.sep, "/")] = _sha256(path)
    volume.commit()
    return {**done, "seconds": seconds, "sha256": hashes}


def _adapter_check(fetched: dict) -> dict:
    """The downloaded files against the committed scan manifest of the adapter repo (``competition/hub/<name>/``)."""
    with open(os.path.join("competition", "hub", ADAPTER_REPO.split("/")[1], "manifest.json"), encoding="utf-8") as f:
        expected = {path: entry["sha256"] for path, entry in json.load(f)["files"].items()}
    found = fetched["sha256"]
    return {
        "repo": ADAPTER_REPO,
        "folder": ADAPTER,
        "returncode": fetched["returncode"],
        "download_seconds": fetched["seconds"],
        "files": len(found),
        "matching_manifest": sum(found.get(path) == sha for path, sha in expected.items()),
        "manifest_files": len(expected),
        "differ_from_manifest": sorted(path for path, sha in expected.items() if found.get(path) != sha),
        "not_in_manifest": sorted(set(found) - set(expected)),
        "adapter_model_sha256": found.get("adapter_model.safetensors"),
    }


@app.function(
    image=vllm_image,
    gpu=GPU,
    volumes={MOUNT: volume},
    secrets=[server_key],
    timeout=TIMEOUT,
    max_containers=1,
    scaledown_window=120,
)
@modal.concurrent(max_inputs=256)
@modal.web_server(port=PORT, startup_timeout=1500)
def serve() -> None:
    # vLLM reads its key from VLLM_API_KEY, which keeps the key out of the arguments it logs.
    command = _vllm_command(ADAPTER, int(_adapter_config(ADAPTER)["r"]) if ADAPTER else None)
    print("vllm launch:", shlex.join(command), flush=True)
    subprocess.Popen(command, env={**_vllm_env(), "HF_HUB_OFFLINE": "1"})


def _get(url: str, timeout: float = 30) -> int:
    """The HTTP status of a GET without a key; 0 when the server cannot be reached."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as reply:
            return reply.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0


@app.function(image=halo_image, volumes={MOUNT: volume}, secrets=[server_key], cpu=4, memory=8192, timeout=TIMEOUT)
def eval_client(url: str, run_id: str, eval_args: list[str], repeats: int) -> dict:
    """Wait for the server, check that it refuses a request without the key, then run the eval ``repeats`` times."""
    _install_checkout()
    started = time.monotonic()
    while _get(f"{url}/health", timeout=120) != 200:
        if time.monotonic() - started > 1500:
            return {"error": "the server did not become healthy within 1500 s"}
        time.sleep(5)
    ready = round(time.monotonic() - started, 1)
    # The eval command lists the served models with the key before it plays, so a refused key stops it there.
    auth = {"without_key": _get(f"{url}/v1/models")}
    runs = []
    for index in range(repeats):
        out = f"{MOUNT}/runs/{run_id}/r{index + 1}"
        args = ["--base_url", f"{url}/v1", "--model", SERVED_NAME, *eval_args, "--output_dir", out]
        runs.append(
            {
                **_run(shlex.join(["python", "-m", "scripts.environments.inference.eval_toolworlds", *args]), TIMEOUT),
                "output_dir": out,
            }
        )
    volume.commit()
    files = {}
    for index, run in enumerate(runs):
        for name in ("table.txt", "summary.json", "episodes.jsonl"):
            path = os.path.join(run["output_dir"], name)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as handle:
                    files[f"r{index + 1}/{name}"] = handle.read()
    return {"server_ready_seconds": ready, "auth": auth, "runs": runs, "files": files}


@app.function(image=halo_image, volumes={MOUNT: volume}, secrets=[server_key], cpu=8, memory=16384, timeout=TIMEOUT)
def eval_jobs(url: str, run_id: str, jobs: list[dict]) -> dict:
    """Wait for the server, then run each job's eval in order. Episodes stay on the Volume under ``runs/<run_id>``;
    the tables, summaries and logs come back and are also kept there in ``result.json``."""
    _install_checkout()
    started = time.monotonic()
    while _get(f"{url}/health", timeout=120) != 200:
        if time.monotonic() - started > 1500:
            return {"error": "the server did not become healthy within 1500 s"}
        time.sleep(5)
    result = {"server_ready_seconds": round(time.monotonic() - started, 1), "auth": {}, "jobs": []}
    result["adapter_config"] = _adapter_config(ADAPTER) if ADAPTER else None
    result["auth"]["without_key"] = _get(f"{url}/v1/models")
    for job in jobs:
        out = f"{MOUNT}/runs/{run_id}/{job['name']}"
        model = [] if "--model" in job["args"] else ["--model", SERVED_NAME]
        args = ["--base_url", f"{url}/v1", *model, *job["args"], "--output_dir", out]
        run = _run(shlex.join(["python", "-m", "scripts.environments.inference.eval_toolworlds", *args]), TIMEOUT)
        run.update(name=job["name"], output_dir=out, files={})
        for name in ("table.txt", "summary.json"):
            path = os.path.join(out, name)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as handle:
                    run["files"][name] = handle.read()
        result["jobs"].append(run)
        with open(f"{MOUNT}/runs/{run_id}/result.json", "w", encoding="utf-8") as handle:
            json.dump(result, handle)
        volume.commit()
    return result


def _refuse_a_second_live_app() -> None:
    """Every ephemeral ``toolworlds`` app serves ``serve`` at the same web address, so a second live app would take
    over the first one's server traffic. Refuses to go on while another such app is live."""
    listed = subprocess.run(
        [sys.executable, "-m", "modal", "app", "list", "--json"], check=True, capture_output=True, text=True
    ).stdout
    live = [a["app_id"] for a in json.loads(listed) if a["description"] == app.name and a["state"] != "stopped"]
    others = [app_id for app_id in live if app_id != app.app_id]
    if others:
        raise SystemExit(f"another {app.name} app is live ({', '.join(others)}): it shares serve's web address")


def _record(kind: str, started: datetime.datetime, extra: dict, stage: str) -> str:
    """Append the run's line to the run log; returns the run id."""
    ended = datetime.datetime.now(datetime.UTC)
    packed = COMMIT != LAUNCHER_COMMIT
    line = {
        "run_id": extra.pop("run_id"),
        "stage": stage,
        "kind": kind,
        "commit": COMMIT,
        **({"launcher_commit": LAUNCHER_COMMIT} if packed else {}),
        "command": "MODAL_PROFILE=halo PYTHONUTF8=1 "
        + (f"TOOLWORLDS_COMMIT={COMMIT} " if packed else "")
        + "modal "
        + " ".join(sys.argv[1:]),
        "gpu_request": GPU,
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_id": app.app_id,
        "started_utc": started.isoformat(timespec="seconds"),
        "ended_utc": ended.isoformat(timespec="seconds"),
        "wall_seconds": round((ended - started).total_seconds(), 1),
        "cost_usd": None,
        **extra,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    return line["run_id"]


def _write(run_id: str, name: str, text: str) -> None:
    path = os.path.join("competition", "runs", run_id, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _run_id(kind: str, started: datetime.datetime, stage: str) -> str:
    return f"{stage}-{kind}-{started.strftime('%Y%m%dT%H%M%SZ')}"


@app.local_entrypoint()
def tests(stage: str, steps: str = "", files: str = "") -> None:
    """Run ``TEST_COMMANDS``, or only the comma-separated indices in ``steps``, one container each; or, with ``files``
    (space-separated test paths), the CPU tier's pytest command on those files alone, in one container, logged as
    ``stepfiles.log``. ``stage`` has no default, so a run id never carries an earlier stage's label."""
    if _uncovered_cpu_tests():
        raise SystemExit(f"CPU_TIER_GROUPS leaves out {_uncovered_cpu_tests()[:5]}: add them to a group")
    _refuse_a_second_live_app()
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id("tests", started, stage)
    if files:
        indices, commands = ["files"], [f"python -m pytest -p no:cacheprovider -q -m cpu -rfE {_XDIST} {files}"]
    else:
        indices = [int(step) for step in steps.split(",")] if steps else list(range(len(TEST_COMMANDS)))
        commands = [TEST_COMMANDS[index] for index in indices]
    results = list(run_test.map(commands))
    for index, result in zip(indices, results, strict=True):
        _write(run_id, f"step{index}.log", f"$ {result['command']}\n{result['output']}\nexit {result['returncode']}\n")
        print(f"[{result['returncode']}] {result['seconds']:>7} s  {result['command']}")
        print("\n".join(result["output"].strip().splitlines()[-3:]))
    extra = {"run_id": run_id, "gpu": None, "image": HALO_IMAGE, "seed": None, "steps": indices}
    if files:
        extra["files"] = files.split()
    _record("tests", started, extra, stage)


@app.local_entrypoint()
def vllm_probe(stage: str) -> None:
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id("vllm-probe", started, stage)
    results = probe_vllm_image.remote()
    _write(run_id, "probe.log", "".join(f"$ {r['command']}\n{r['output']}\nexit {r['returncode']}\n" for r in results))
    for result in results:
        print(f"[{result['returncode']}] {result['command']}\n{result['output'].strip()}")
    _record("vllm-probe", started, {"run_id": run_id, "gpu": None, "image": VLLM_IMAGE, "seed": None}, stage)


@app.local_entrypoint()
def smoke(stage: str, seed: int = 0, tasks_per_skin: int = 10, task_set: str = "dev", repeats: int = 2) -> None:
    if ADAPTER:
        raise SystemExit("smoke serves the base model: unset TOOLWORLDS_ADAPTER, or run evals for an adapter")
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id("smoke", started, stage)
    fetched = fetch_model.remote()
    print(f"model fetch: exit {fetched['returncode']} in {fetched['seconds']} s")
    eval_args = ["--seed", str(seed), "--set", task_set, "--tasks-per-skin", str(tasks_per_skin)]
    result = eval_client.remote(serve.get_web_url(), run_id, eval_args, repeats)
    for name, text in result.pop("files", {}).items():
        _write(run_id, name, text)
    for index, run in enumerate(result.get("runs", [])):
        _write(run_id, f"r{index + 1}/eval.log", f"$ {run['command']}\n{run['output']}\nexit {run['returncode']}\n")
        print(f"run {index + 1}: exit {run['returncode']} in {run['seconds']} s")
        print("\n".join(run["output"].strip().splitlines()[-16:]))
    print(f"server ready after {result.get('server_ready_seconds')} s; auth {result.get('auth')}")
    timings = {"model_fetch_seconds": fetched["seconds"], "server_ready_seconds": result.get("server_ready_seconds")}
    timings["eval_seconds"] = [run["seconds"] for run in result.get("runs", [])]
    _record(
        "smoke",
        started,
        {
            "run_id": run_id,
            "gpu": GPU,
            "image": [VLLM_IMAGE, HALO_IMAGE],
            "seed": seed,
            "eval_args": eval_args,
            "repeats": repeats,
            "vllm_command": shlex.join([*VLLM_SERVE, *REQUEST_LOG_FLAGS]),
            "auth": result.get("auth"),
            "timings": timings,
            "error": result.get("error"),
        },
        stage,
    )


@app.local_entrypoint()
def evals(plan: str, stage: str) -> None:
    """``plan`` is a committed JSON file: ``{"stage": "03", "label": "...", "jobs": [{"name": ..., "args": [...]}]}``,
    each job's args those of the eval command without the server, model and output flags. ``stage`` must match the
    plan's."""
    _refuse_a_second_live_app()
    with open(plan, encoding="utf-8") as handle:
        spec = json.load(handle)
    if spec["stage"] != stage:
        raise SystemExit(f"--stage {stage} differs from the plan's stage {spec['stage']}")
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id(spec["label"], started, spec["stage"])
    print(f"run {run_id}, app {app.app_id}", flush=True)
    fetched = fetch_model.remote()
    print(f"model fetch: exit {fetched['returncode']} in {fetched['seconds']} s", flush=True)
    adapter_check = _adapter_check(fetch_adapter.remote(ADAPTER_REPO, ADAPTER)) if ADAPTER_REPO else None
    if adapter_check is not None:
        print(f"adapter: {json.dumps(adapter_check)}", flush=True)
        if adapter_check["returncode"] or adapter_check["differ_from_manifest"]:
            extra = {"run_id": run_id, "gpu": None, "plan": plan, "adapter_check": adapter_check}
            _record("evals", started, {**extra, "error": "the downloaded adapter differs from its manifest"}, stage)
            raise SystemExit("the downloaded adapter differs from its committed manifest: no server started")
    result = eval_jobs.remote(serve.get_web_url(), run_id, spec["jobs"])
    for run in result.get("jobs", []):
        for name, text in run.pop("files").items():
            _write(run_id, f"{run['name']}/{name}", text)
        _write(run_id, f"{run['name']}/eval.log", f"$ {run['command']}\n{run['output']}\nexit {run['returncode']}\n")
        print(f"{run['name']}: exit {run['returncode']} in {run['seconds']} s")
        print("\n".join(run["output"].strip().splitlines()[-4:]))
    print(f"server ready after {result.get('server_ready_seconds')} s; auth {result.get('auth')}")
    _record(
        "evals",
        started,
        {
            "run_id": run_id,
            "gpu": GPU,
            "image": [VLLM_IMAGE, HALO_IMAGE],
            "plan": plan,
            "jobs": spec["jobs"],
            "episodes_on_volume": f"halo-toolworlds:/runs/{run_id}",
            "adapter": ADAPTER or None,
            "adapter_check": adapter_check,
            "adapter_config": result.get("adapter_config"),
            "vllm_command": shlex.join(
                _vllm_command(ADAPTER, int(result["adapter_config"]["r"]) if result.get("adapter_config") else None)
            ),
            "auth": result.get("auth"),
            "timings": {
                "model_fetch_seconds": fetched["seconds"],
                "server_ready_seconds": result.get("server_ready_seconds"),
                "eval_seconds": {run["name"]: run["seconds"] for run in result.get("jobs", [])},
            },
            "error": result.get("error"),
        },
        spec["stage"],
    )


@app.function(image=halo_image, volumes={MOUNT: volume}, cpu=4, memory=8192, timeout=1800)
def volume_job(command: str) -> dict:
    """One command in Halo's image on the uploaded checkout, with the Volume (and its saved episodes) at ``/mnt/halo``."""
    _install_checkout()
    result = _run(command, timeout=1700)
    volume.commit()
    return result


@app.local_entrypoint()
def on_volume(command: str, label: str, stage: str) -> None:
    """Run ``command`` (paths under ``/mnt/halo``) in a CPU container and keep its output in the run log."""
    _refuse_a_second_live_app()
    started = datetime.datetime.now(datetime.UTC)
    run_id = _run_id(label, started, stage)
    result = volume_job.remote(command)
    _write(run_id, "job.log", f"$ {result['command']}\n{result['output']}\nexit {result['returncode']}\n")
    print(f"[{result['returncode']}] {result['seconds']} s\n" + "\n".join(result["output"].strip().splitlines()[-30:]))
    _record("on-volume", started, {"run_id": run_id, "gpu": None, "image": HALO_IMAGE, "seed": None}, stage)


@app.function(image=halo_image, volumes={MOUNT: volume}, secrets=[hf_secret], cpu=2, memory=4096, timeout=1800)
def upload_private_dataset(path: str, repo_name: str, path_in_repo: str) -> dict:
    """Upload one Volume file into a private dataset repo of the token's own account; creates the repo private."""
    api = HfApi()
    repo_id = f"{api.whoami()['name']}/{repo_name}"
    api.create_repo(repo_id, repo_type="dataset", private=True, exist_ok=True)
    if not api.repo_info(repo_id, repo_type="dataset").private:
        raise RuntimeError(f"{repo_id} exists and is public: refusing to upload into it")
    commit = api.upload_file(path_or_fileobj=path, path_in_repo=path_in_repo, repo_id=repo_id, repo_type="dataset")
    info = api.repo_info(repo_id, repo_type="dataset")
    return {"repo_id": repo_id, "private": info.private, "hf_commit": commit.oid, "path_in_repo": path_in_repo}


@app.local_entrypoint()
def upload(path: str, repo_name: str, path_in_repo: str, stage: str) -> None:
    """Upload ``path`` (under ``/mnt/halo``) to the private dataset repo ``repo_name``; HF_TOKEN goes only here."""
    _refuse_a_second_live_app()
    started = datetime.datetime.now(datetime.UTC)
    result = upload_private_dataset.remote(path, repo_name, path_in_repo)
    print(result)
    _record("upload", started, {"run_id": _run_id("upload", started, stage), "gpu": None, **result}, stage)
