"""Run the toolworlds on-policy jobs on Hugging Face Jobs from a clean checkout at the pushed tip of its branch.

The rollout server (Halo's vLLM image) and the trainer (Halo's training image) run as two jobs in one network group;
the trainer reaches the server at ``${HF_NETWORK_GROUP_PREFIX}vllm``. The tracked files of ``HEAD`` go up as one archive
(no ``.git``, ``.env`` or ``.venv``) into the private bucket, and the trainer job replaces the image's ``/workspace``
with them, so the Halo that trains is the branch's. Outputs land in the bucket under ``runs/<run id>``. Every job starts
detached with a timeout. ``HF_TOKEN`` is read from ``.env`` for the API calls made here and is given to no job. The
server gets no key; a trainer gets one only with ``--judge-key NAME=ENV_NAME``: the ``.env`` value of ``ENV_NAME`` as a
job secret named ``NAME``, the variable its judge reads.
``check-server`` and ``check-client`` are the general check's two jobs (``general_check_server.sh``, which serves the
base and the adapters of ``competition/general_check/items.json`` until the client releases it, and
``general_check_client.sh``, which runs the benchmarks and writes to ``runs/<run id>`` of the bucket).
``record`` appends a finished job's line to ``competition/runs/runs.jsonl`` and keeps its log beside it.

    python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds bucket
    python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds probe --stage 05
    python -X utf8 -m ...hf_jobs_toolworlds server --stage 05 --group <group> --timeout 2h30m
    python -X utf8 -m ...hf_jobs_toolworlds trainer --stage 05 --group <group> --kind template \\
        --config competition/configs/05-template-react-math-smoke.yaml --timeout 40m
    python -X utf8 -m ...hf_jobs_toolworlds check-server --stage 09 --group <group> --timeout 45m
    python -X utf8 -m ...hf_jobs_toolworlds check-client --stage 09 --group <group> --timeout 90m [--mode dry-run]
    python -X utf8 -m ...hf_jobs_toolworlds check-client --stage 09 --timeout 45m --mode single
    python -X utf8 -m ...hf_jobs_toolworlds wait <job id> --pattern '<regex>' --seconds 480
    python -X utf8 -m ...hf_jobs_toolworlds logs <job id> --grep '<regex>' --tail 40
    python -X utf8 -m ...hf_jobs_toolworlds ps | cancel <job id> | record <job id> [--ended-utc <time>]
    python -X utf8 -m ...hf_jobs_toolworlds fetch <run id>/<path> <local dir>
    python -X utf8 -m ...hf_jobs_toolworlds put <local file> <name under rows/>
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time

from huggingface_hub import HfApi, Volume

TRAINER_IMAGE = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
VLLM_IMAGE = "public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0"
MODEL = "Qwen/Qwen3-4B-Instruct-2507"
SERVER_ALIAS = "vllm"
BUCKET = "toolworlds-runs"
MOUNT = "/outputs"
BRANCH = "work"
RUN_LOG = "competition/runs/runs.jsonl"
# The eval server's flags (competition/toolworlds.md) under the model's Hub name, which the trainer requests, plus the
# weight transfer the trainer pushes through. No key: the rollout client sends none, and the group is the boundary.
VLLM_SERVE = [
    "vllm", "serve", MODEL,
    "--host", "0.0.0.0",
    "--port", "8000",
    "--dtype", "auto",
    "--enable-auto-tool-choice",
    "--tool-call-parser", "hermes",
    "--enable-prefix-caching",
    "--return-tokens-as-token-ids",
    "--logprobs-mode", "processed_logprobs",
    "--max-model-len", "32768",
    "--weight-transfer-config", '{"backend":"nccl"}',
]  # fmt: skip
# A line every 30 s in the job log, so the log holds the GPU memory curve and its peak.
GPU_MEMORY_LOOP = (
    '(while true; do echo "gpu_mem_used_mib $(date -u +%H:%M:%S) '
    '$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)"; sleep 30; done) &'
)


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def _require_pushed_clean_checkout() -> str:
    """``HEAD``: refuses a modified tracked file, or a ``HEAD`` that is not ``origin/<branch>``."""
    if _git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("tracked files are modified: commit and push before launching a job")
    head, pushed = _git("rev-parse", "HEAD"), _git("rev-parse", f"origin/{BRANCH}")
    if head != pushed:
        raise SystemExit(f"HEAD {head[:12]} is not origin/{BRANCH} {pushed[:12]}: push before launching a job")
    return head


def _checkout_archive(commit: str) -> str:
    path = os.path.join(tempfile.mkdtemp(prefix="toolworlds-"), f"{commit}.tar.gz")
    subprocess.run(["git", "archive", "--format=tar.gz", "-o", path, commit], check=True)
    with tarfile.open(path) as archive:
        names = archive.getnames()
    excluded = [n for n in names if n == ".env" or n.startswith((".git/", ".venv/")) or n.endswith("/.env")]
    if excluded:
        raise SystemExit(f"the archive holds files that must stay local: {excluded[:5]}")
    return path


def _upload_checkout(api: HfApi, bucket_id: str, commit: str) -> str:
    """The archive of ``commit`` into the bucket; returns the shell line that unpacks it in a job."""
    api.batch_bucket_files(bucket_id, add=[(_checkout_archive(commit), f"code/{commit}.tar.gz")])
    return f"tar -xzf {MOUNT}/code/{commit}.tar.gz"


def _env_file_value(name: str) -> str:
    """One value from the checkout's ``.env``, never printed."""
    with open(".env", encoding="utf-8") as handle:
        for line in handle:
            key, _, value = line.strip().partition("=")
            if key == name and value:
                return value.strip().strip('"').strip("'")
    raise SystemExit(f"{name} is empty or missing in .env")


def _api() -> HfApi:
    return HfApi(token=_env_file_value("HF_TOKEN"))


def _bucket_id(api: HfApi) -> str:
    return f"{api.whoami()['name']}/{BUCKET}"


def _require_private_bucket(api: HfApi) -> str:
    bucket_id = _bucket_id(api)
    if not api.bucket_info(bucket_id).private:
        raise SystemExit(f"bucket {bucket_id} is public: make it private before any job writes to it")
    return bucket_id


def _run_id(stage: str, label: str) -> str:
    return f"{stage}-{label}-{datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%SZ')}"


def _labels(stage: str, run_id: str, role: str, commit: str) -> dict[str, str]:
    return {"stage": stage, "run": run_id, "role": role, "commit": commit}


def _print_job(job, run_id: str) -> None:
    print(f"job {job.id} run {run_id} status {job.status.stage}")
    print(f"url {job.url}")


def cmd_bucket(args: argparse.Namespace) -> None:
    """Create the output bucket private if it is missing, then print its visibility."""
    api = _api()
    bucket_id = _bucket_id(api)
    api.create_bucket(bucket_id, private=True, exist_ok=True)
    print(f"bucket {bucket_id} private={api.bucket_info(bucket_id).private}")


def cmd_probe(args: argparse.Namespace) -> None:
    """A short CPU job that prints the training image's Halo version and the container's resources."""
    api = _api()
    commit = _require_pushed_clean_checkout()
    run_id = _run_id(args.stage, "probe")
    script = (
        "python -c \"import importlib.metadata as m; print('halo', m.version('halo'))\"; "
        "python --version; nproc; free -g | head -2; df -h / /dev/shm | tail -n +1; "
        "echo HF_JOB_ID=$HF_JOB_ID"
    )
    job = api.run_job(
        image=TRAINER_IMAGE,
        command=["bash", "-c", script],
        flavor="cpu-basic",
        timeout=args.timeout,
        labels=_labels(args.stage, run_id, "probe", commit),
    )
    _print_job(job, run_id)


def cmd_server(args: argparse.Namespace) -> None:
    """The rollout server: Halo's vLLM image in the network group under the alias ``vllm``, no secret, no volume."""
    api = _api()
    commit = _require_pushed_clean_checkout()
    run_id = _run_id(args.stage, "server")
    command = ["bash", "-c", f'{GPU_MEMORY_LOOP} exec "$@"', "vllm-server", *VLLM_SERVE]
    job = api.run_job(
        image=VLLM_IMAGE,
        command=command,
        env={"VLLM_SERVER_DEV_MODE": "1"},
        flavor="h200",
        timeout=args.timeout,
        network_group=args.group,
        network_aliases=[SERVER_ALIAS],
        labels=_labels(args.stage, run_id, "server", commit),
    )
    _print_job(job, run_id)
    print("vllm:", shlex.join(VLLM_SERVE))


def cmd_trainer(args: argparse.Namespace) -> None:
    """The trainer: Halo's training image on one H200 in the group, the branch's checkout from the bucket, outputs in
    the bucket under ``runs/<run id>``."""
    api = _api()
    commit = _require_pushed_clean_checkout()
    bucket_id = _require_private_bucket(api)
    if not os.path.exists(args.config):
        raise SystemExit(f"no config {args.config}")
    if (args.kind == "pilot") != bool(args.rows and args.rows_sha256):
        raise SystemExit("--rows and --rows-sha256 go with --kind pilot, and only with it")
    secrets = None
    if args.judge_key:
        name, _, env_name = args.judge_key.partition("=")
        if not (name and env_name):
            raise SystemExit("--judge-key takes NAME=ENV_NAME: the secret's name in the job and its name in .env")
        secrets = {name: _env_file_value(env_name)}
    run_id = _run_id(args.stage, args.label)
    unpack = _upload_checkout(api, bucket_id, commit)
    out = f"{MOUNT}/runs/{run_id}"
    script = (
        f"set -euo pipefail; find /workspace -mindepth 1 -delete; {unpack} -C /workspace; cd /workspace; "
        f"exec bash scripts/environments/training/hf_job_entry.sh {args.kind} {args.config} {out}"
    )
    job = api.run_job(
        image=TRAINER_IMAGE,
        command=["bash", "-c", script],
        env={
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
            "TOOLWORLDS_COMMIT": commit,
            **(
                {"TOOLWORLDS_ROWS": f"{MOUNT}/{args.rows}", "TOOLWORLDS_ROWS_SHA256": args.rows_sha256}
                if args.kind == "pilot"
                else {}
            ),
        },
        secrets=secrets,
        flavor="h200",
        timeout=args.timeout,
        network_group=args.group,
        volumes=[Volume(type="bucket", source=bucket_id, mount_path=MOUNT)],
        labels=_labels(args.stage, run_id, f"trainer-{args.kind}", commit),
    )
    _print_job(job, run_id)
    print(f"outputs hf://buckets/{bucket_id}/runs/{run_id}")


def cmd_check_server(args: argparse.Namespace) -> None:
    """The general check's server: Halo's vLLM image on one GPU under the alias ``vllm``, the bucket mounted for the
    adapters, no secret; it ends when the client releases it, or at the timeout."""
    api = _api()
    commit = _require_pushed_clean_checkout()
    bucket_id = _require_private_bucket(api)
    run_id = _run_id(args.stage, "check-server")
    unpack = _upload_checkout(api, bucket_id, commit)
    script = (
        f"set -euo pipefail; mkdir -p /tmp/checkout; {unpack} -C /tmp/checkout; cd /tmp/checkout; "
        f"exec bash scripts/environments/inference/general_check_server.sh {MOUNT}"
    )
    job = api.run_job(
        image=VLLM_IMAGE,
        command=["bash", "-c", script],
        flavor=args.flavor,
        timeout=args.timeout,
        network_group=args.group,
        network_aliases=[SERVER_ALIAS],
        volumes=[Volume(type="bucket", source=bucket_id, mount_path=MOUNT)],
        labels=_labels(args.stage, run_id, "check-server", commit),
    )
    _print_job(job, run_id)


def cmd_check_client(args: argparse.Namespace) -> None:
    """The general check's client: Halo's training image, the branch's checkout, outputs in the bucket under
    ``runs/<run id>``. ``full`` reaches the check-server job of its group from a CPU flavor; ``single`` serves the
    models inside the job itself on an H200, where Hugging Face offers no CPU flavor beside one; ``dry-run`` serves
    a mock inside a CPU job."""
    api = _api()
    commit = _require_pushed_clean_checkout()
    bucket_id = _require_private_bucket(api)
    if args.mode == "full" and not args.group:
        raise SystemExit("--group is required for the full check: the client reaches the server inside it")
    flavor = args.flavor or ("h200" if args.mode == "single" else "cpu-upgrade")
    run_id = _run_id(args.stage, "check-dry" if args.mode == "dry-run" else "check")
    unpack = _upload_checkout(api, bucket_id, commit)
    out = f"{MOUNT}/runs/{run_id}"
    script = (
        f"set -euo pipefail; find /workspace -mindepth 1 -delete; {unpack} -C /workspace; cd /workspace; "
        f"exec bash scripts/environments/inference/general_check_client.sh {out} {args.mode}"
    )
    job = api.run_job(
        image=TRAINER_IMAGE,
        command=["bash", "-c", script],
        env={"TOOLWORLDS_COMMIT": commit},
        flavor=flavor,
        timeout=args.timeout,
        network_group=args.group,
        volumes=[Volume(type="bucket", source=bucket_id, mount_path=MOUNT)],
        labels=_labels(args.stage, run_id, f"check-client-{args.mode}", commit),
    )
    _print_job(job, run_id)
    print(f"outputs hf://buckets/{bucket_id}/runs/{run_id}")


def _durations(job) -> str:
    d = job.durations
    if d is None:
        return "durations n/a"
    return f"scheduling {d.scheduling_secs} s, running {d.running_secs} s, total {d.total_secs} s"


def cmd_status(args: argparse.Namespace) -> None:
    api = _api()
    for job_id in args.jobs:
        job = api.inspect_job(job_id=job_id)
        print(f"{job.id} {job.status.stage} {job.status.message or ''} | {_durations(job)} | {job.labels}")


def cmd_ps(args: argparse.Namespace) -> None:
    """Every job of the account that is not finished."""
    api = _api()
    live = [j for j in api.list_jobs() if j.status.stage in ("SCHEDULING", "RUNNING")]
    print(f"{len(live)} job(s) scheduling or running")
    for job in live:
        print(
            f"{job.id} {job.status.stage} {getattr(job.flavor, 'value', job.flavor)} | {_durations(job)} | {job.labels}"
        )


def _log_lines(api: HfApi, job_id: str) -> list[str]:
    return [line.rstrip("\n") for line in api.fetch_job_logs(job_id=job_id)]


def cmd_logs(args: argparse.Namespace) -> None:
    lines = _log_lines(_api(), args.job)
    if args.grep:
        lines = [line for line in lines if re.search(args.grep, line)]
    print(f"{len(lines)} line(s)")
    print("\n".join(line[: args.width] for line in lines[-args.tail :]))


def cmd_wait(args: argparse.Namespace) -> None:
    """Poll every ``--every`` seconds until a log line matches ``--pattern``, the job ends, or ``--seconds`` pass."""
    api = _api()
    deadline = time.monotonic() + args.seconds
    while True:
        job = api.inspect_job(job_id=args.job)
        lines = _log_lines(api, args.job)
        hits = [line for line in lines if re.search(args.pattern, line)]
        ended = job.status.stage not in ("SCHEDULING", "RUNNING")
        if hits or ended or time.monotonic() > deadline:
            print(f"{job.status.stage} {job.status.message or ''} | {_durations(job)} | {len(lines)} log lines")
            print("\n".join(line[: args.width] for line in hits[-args.tail :]))
            if ended and not hits:
                print("\n".join(line[: args.width] for line in lines[-args.tail :]))
            return
        time.sleep(args.every)


def cmd_cancel(args: argparse.Namespace) -> None:
    api = _api()
    api.cancel_job(job_id=args.job)
    # The API gives a cancelled job no finish time or durations; ``record --ended-utc`` takes this one.
    cancelled = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    print(f"{args.job} {api.inspect_job(job_id=args.job).status.stage} at {cancelled}")


def cmd_put(args: argparse.Namespace) -> None:
    """Upload one local file into the private bucket under ``rows/`` and read back its size; prints its sha256."""
    api = _api()
    bucket_id = _require_private_bucket(api)
    with open(args.file, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    target = f"rows/{args.name}"
    api.batch_bucket_files(bucket_id, add=[(args.file, target)])
    print(f"hf://buckets/{bucket_id}/{target} sha256 {digest} bytes {os.path.getsize(args.file)}")


def cmd_fetch(args: argparse.Namespace) -> None:
    """Copy ``runs/<path>`` of the private bucket into a local directory (outputs stay out of git)."""
    api = _api()
    bucket_id = _require_private_bucket(api)
    api.sync_bucket(f"hf://buckets/{bucket_id}/runs/{args.path}", args.dest, include=args.include, quiet=True)
    files = [os.path.join(root, name) for root, _, names in os.walk(args.dest) for name in names]
    print(f"{len(files)} file(s), {sum(os.path.getsize(f) for f in files) / 1e6:.1f} MB in {args.dest}")


def _iso(value) -> str | None:
    return value.isoformat(timespec="seconds") if value else None


def cmd_record(args: argparse.Namespace) -> None:
    """Append the finished job's line to the run log and keep its log beside it; refuses a job still running."""
    api = _api()
    job = api.inspect_job(job_id=args.job)
    if job.status.stage in ("SCHEDULING", "RUNNING"):
        raise SystemExit(f"{job.id} is {job.status.stage}: cancel it or wait before recording")
    prices = {h.name: h for h in api.list_jobs_hardware()}
    flavor = str(getattr(job.flavor, "value", job.flavor))
    hardware = prices.get(flavor)
    running = job.durations.running_secs if job.durations else None
    finished, ended_source = job.finished_at, "api"
    if finished is None and args.ended_utc:
        finished, ended_source = datetime.datetime.fromisoformat(args.ended_utc), "cancel time printed by the launcher"
    if running is None and finished is not None and job.started_at is not None:
        running = round((finished - job.started_at).total_seconds())
    per_minute = hardware.unit_cost_usd if hardware and hardware.unit_label == "minute" else None
    labels = job.labels or {}
    run_id = labels.get("run", job.id)
    line = {
        "run_id": run_id,
        "stage": labels.get("stage"),
        "kind": f"hf-job-{labels.get('role')}",
        "commit": labels.get("commit"),
        "command": shlex.join(job.command or []),
        "platform": "hf-jobs",
        "job_id": job.id,
        "job_url": job.url,
        "flavor": flavor,
        "image": job.docker_image,
        "network": {"group": job.network.group, "aliases": job.network.aliases} if job.network else None,
        "environment": job.environment,
        "secrets": sorted(job.secrets or {}),
        "volumes": [f"{v.type}:{v.source}:{v.mount_path}" for v in job.volumes or []],
        "status": str(job.status.stage),
        "status_message": job.status.message,
        "created_utc": _iso(job.created_at),
        "started_utc": _iso(job.started_at),
        "finished_utc": _iso(finished),
        "finished_source": ended_source,
        "scheduling_seconds": job.durations.scheduling_secs if job.durations else None,
        "running_seconds": running,
        "total_seconds": job.durations.total_secs if job.durations else None,
        "price_usd_per_minute": per_minute,
        "cost_usd": round(running / 60 * per_minute, 4) if running is not None and per_minute else None,
        "cost_basis": "running seconds x the flavor's listed price; the billing page is the authority",
        "note": args.note,
    }
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    log_dir = os.path.join("competition", "runs", run_id)
    os.makedirs(log_dir, exist_ok=True)
    text = "\n".join(_log_lines(api, job.id)) + "\n"
    with open(os.path.join(log_dir, "job.log"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(f"{run_id}: {line['status']}, running {running} s, cost ${line['cost_usd']}, log {len(text)} chars")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("bucket").set_defaults(func=cmd_bucket)
    probe = sub.add_parser("probe")
    probe.add_argument("--stage", required=True, help="the stage label in the run id and the run log")
    probe.add_argument(
        "--timeout", default="15m", help="the job's time limit, as Hugging Face Jobs reads it (15m, 3h)"
    )
    probe.set_defaults(func=cmd_probe)
    server = sub.add_parser("server")
    server.add_argument("--stage", required=True, help="the stage label in the run id and the run log")
    server.add_argument("--group", required=True, help="the network group the server shares with its trainer")
    server.add_argument(
        "--timeout", required=True, help="the job's time limit, as Hugging Face Jobs reads it (15m, 3h)"
    )
    server.set_defaults(func=cmd_server)
    trainer = sub.add_parser("trainer")
    trainer.add_argument("--stage", required=True, help="the stage label in the run id and the run log")
    trainer.add_argument("--group", required=True, help="the network group of the server job")
    trainer.add_argument(
        "--kind",
        choices=("template", "toolworlds", "speed", "pilot"),
        required=True,
        help="the run hf_job_entry.sh starts; pilot takes --rows and --rows-sha256",
    )
    trainer.add_argument("--rows", default=None, help="pilot: the row file's path in the bucket, e.g. rows/x.jsonl")
    trainer.add_argument("--rows-sha256", default=None, help="pilot: the row file's sha256, checked in the job")
    trainer.add_argument("--config", required=True, help="the training config, a path in the checkout")
    trainer.add_argument("--label", required=True, help="run id label, e.g. a-template")
    trainer.add_argument(
        "--timeout", required=True, help="the job's time limit, as Hugging Face Jobs reads it (15m, 3h)"
    )
    trainer.add_argument(
        "--judge-key", default=None, help="NAME=ENV_NAME: the .env value of ENV_NAME as the job secret NAME"
    )
    trainer.set_defaults(func=cmd_trainer)
    check_server = sub.add_parser("check-server")
    check_server.add_argument("--stage", required=True, help="the stage label in the run id and the run log")
    check_server.add_argument("--group", required=True, help="the network group the client joins")
    check_server.add_argument(
        "--timeout", required=True, help="the job's time limit, as Hugging Face Jobs reads it (15m, 3h)"
    )
    check_server.add_argument("--flavor", default="h200", help="the server job's hardware flavor")
    check_server.set_defaults(func=cmd_check_server)
    check_client = sub.add_parser("check-client")
    check_client.add_argument("--stage", required=True, help="the stage label in the run id and the run log")
    check_client.add_argument(
        "--group", default=None, help="the check-server job's network group, needed with --mode full"
    )
    check_client.add_argument(
        "--timeout", required=True, help="the job's time limit, as Hugging Face Jobs reads it (15m, 3h)"
    )
    check_client.add_argument("--flavor", default=None, help="default: h200 for --mode single, else cpu-upgrade")
    check_client.add_argument(
        "--mode",
        choices=("full", "single", "dry-run"),
        default="full",
        help="full: a CPU client beside a check-server job; single: server and client in one H200 job; dry-run: a mock server in a CPU job",
    )
    check_client.set_defaults(func=cmd_check_client)
    status = sub.add_parser("status")
    status.add_argument("jobs", nargs="+", help="Hugging Face job ids")
    status.set_defaults(func=cmd_status)
    sub.add_parser("ps").set_defaults(func=cmd_ps)
    logs = sub.add_parser("logs")
    logs.add_argument("job", help="a Hugging Face job id")
    logs.add_argument("--grep", default=None, help="only the lines matching this regular expression")
    logs.add_argument("--tail", type=int, default=40, help="lines printed from the end")
    logs.add_argument("--width", type=int, default=300, help="characters kept of each line")
    logs.set_defaults(func=cmd_logs)
    wait = sub.add_parser("wait")
    wait.add_argument("job", help="a Hugging Face job id")
    wait.add_argument("--pattern", required=True, help="regular expression to wait for in the job's log")
    wait.add_argument("--seconds", type=int, default=480, help="how long to wait")
    wait.add_argument("--every", type=int, default=30, help="seconds between reads of the log")
    wait.add_argument("--tail", type=int, default=20, help="lines printed from the end")
    wait.add_argument("--width", type=int, default=300, help="characters kept of each line")
    wait.set_defaults(func=cmd_wait)
    cancel = sub.add_parser("cancel")
    cancel.add_argument("job", help="a Hugging Face job id")
    cancel.set_defaults(func=cmd_cancel)
    fetch = sub.add_parser("fetch")
    fetch.add_argument("path", help="path under runs/ in the bucket")
    fetch.add_argument("dest", help="local directory")
    fetch.add_argument("--include", nargs="*", default=None, help="glob patterns to copy, default all")
    fetch.set_defaults(func=cmd_fetch)
    put = sub.add_parser("put")
    put.add_argument("file", help="local file")
    put.add_argument("name", help="file name under rows/ in the bucket")
    put.set_defaults(func=cmd_put)
    record = sub.add_parser("record")
    record.add_argument("job", help="a Hugging Face job id")
    record.add_argument("--note", default=None, help="a note for the run log's line")
    record.add_argument("--ended-utc", default=None, help="end time of a cancelled job, which the API leaves empty")
    record.set_defaults(func=cmd_record)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    sys.exit(main())
