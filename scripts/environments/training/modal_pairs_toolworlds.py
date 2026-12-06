"""Run a toolworlds training pair on Modal: the trainer in Halo's training image on one H200 and the rollout server in
Halo's vLLM image on another, with the commands, flags, configs, rows and output layout of the Hugging Face pairs.

The vLLM launch is ``hf_jobs_toolworlds.VLLM_SERVE`` and the trainer runs ``hf_job_entry.sh`` from the pushed checkout,
as on Hugging Face. The two containers reach each other over Modal's private network (i6pn), which is IPv6 only and
joins only containers of one region and cloud, while Halo's weight sync is IPv4 only: the client resolves the host with
``gethostbyname`` and the rendezvous store listens on ``AF_INET``. So each side relays over i6pn the IPv4 ports the
other dials: the trainer reaches the server at ``http://127.0.0.1:8000`` (relayed to vLLM's port 8000), and the
server's workers reach the trainer's store at ``127.0.0.1:51216`` (relayed to the trainer's store on its loopback).
NCCL itself joins over i6pn (``NCCL_SOCKET_FAMILY=AF_INET6`` on the i6pn interface, a host id per container).

Modal pins no cloud, so a CPU conductor keeps a pool of server and trainer candidates, keeps the first pair whose
trainer reaches its server over i6pn and ends the rest before any work; then it waits for the trainer, releases the
server, and copies ``runs/<run id>`` from the Volume into the private bucket, where the Hugging Face runs keep theirs.
The server also stops when the trainer's heartbeat goes stale, so a cancelled trainer releases it.

    TOOLWORLDS_PAIR_LABEL=<label> MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal run --detach \\
        -m scripts.environments.training.modal_pairs_toolworlds::pair --stage 09b --label <label> \\
        --config competition/configs/<config> [--trainer-minutes 160 --server-minutes 170 --search-minutes 30]
    TOOLWORLDS_JUDGE_KEY=OPENAI_API_KEY=OPENAI_API_KEY_JOBS TOOLWORLDS_PAIR_LABEL=... modal run ... ::pair ...
    TOOLWORLDS_PAIR_LABEL=nettest MODAL_PROFILE=halo modal run -m ...modal_pairs_toolworlds::nettest --stage 09b
    TOOLWORLDS_PAIR_LABEL=record MODAL_PROFILE=halo modal run -m ...modal_pairs_toolworlds::record --run-id <run id>
"""

import asyncio
import collections
import datetime
import json
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request

import modal
from huggingface_hub import HfApi

TRAINER_IMAGE = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
VLLM_IMAGE = "public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0"
GPU = "H200"
MOUNT = "/mnt/halo"
CHECKOUT_ARCHIVE = "/opt/toolworlds/checkout.tar.gz"
VLLM_PYTHONPATH_FILE = "/opt/toolworlds/vllm_pythonpath"
RUN_LOG = "competition/runs/runs.jsonl"
PAIRS_DICT = "toolworlds-pairs"
ROWS = f"{MOUNT}/rows/06/train.records_api.filtered.jsonl"
ROWS_SHA256 = "a05ab8ee4797fd34b9e00d4edf5f8171476f2492e2abaeef80e6c40c940bfc37"
# vLLM's own port (hf_jobs_toolworlds.VLLM_SERVE), the port the server relays it on over i6pn, the rendezvous port
# Halo's client binds (rollout_group_port's default) and the port the trainer relays it on over i6pn.
SERVER_PORT = 8000
SERVER_RELAY_PORT = 8001
GROUP_PORT = 51216
GROUP_RELAY_PORT = 51316
SERVER_URL = f"http://127.0.0.1:{SERVER_PORT}"
HEARTBEAT_SECONDS = 30
MAX_TIMEOUT = 24 * 3600
TRAINER_RESOURCES = {"cpu": 8.0, "memory": 65536}
SERVER_RESOURCES = {"cpu": 4.0, "memory": 32768}

app = modal.App(f"toolworlds-pair-{os.environ.get('TOOLWORLDS_PAIR_LABEL', 'run')}")
volume = modal.Volume.from_name("halo-toolworlds", create_if_missing=True, version=2)

if modal.is_local():
    from scripts.environments.training import hf_jobs_toolworlds as hf

    if (TRAINER_IMAGE, VLLM_IMAGE) != (hf.TRAINER_IMAGE, hf.VLLM_IMAGE):
        raise SystemExit("the Modal pair's images differ from the Hugging Face pair's")
    COMMIT = hf._require_pushed_clean_checkout()
    _ARCHIVE = hf._checkout_archive(COMMIT)
    hf_secret = modal.Secret.from_dict({"HF_TOKEN": hf._env_file_value("HF_TOKEN")})
    # TOOLWORLDS_JUDGE_KEY=NAME=ENV_NAME: the .env value of ENV_NAME as the trainer's variable NAME, as --judge-key does.
    _judge = os.environ.get("TOOLWORLDS_JUDGE_KEY", "")
    _name, _, _env_name = _judge.partition("=")
    if _judge and not (_name and _env_name):
        raise SystemExit("TOOLWORLDS_JUDGE_KEY takes NAME=ENV_NAME")
    judge_secret = modal.Secret.from_dict({_name: hf._env_file_value(_env_name)} if _judge else {})
    JUDGE_SECRET_NAMES = [_name] if _judge else []
else:
    COMMIT, _ARCHIVE, JUDGE_SECRET_NAMES = os.environ.get("TOOLWORLDS_COMMIT", ""), None, []
    hf_secret = judge_secret = modal.Secret.from_dict({})

halo_image = (
    modal.Image.from_registry(TRAINER_IMAGE)
    .entrypoint([])
    .env({"PYTHONPATH": "/workspace", "HF_HOME": f"{MOUNT}/hf", "TOOLWORLDS_COMMIT": COMMIT})
)
if _ARCHIVE is not None:
    halo_image = halo_image.add_local_file(_ARCHIVE, CHECKOUT_ARCHIVE)
# As in modal_toolworlds: the image's PYTHONPATH (Halo's vLLM patches) is saved and given back to vLLM only, since its
# sitecustomize shadows the one Modal's runtime needs.
vllm_image = (
    modal.Image.from_registry(VLLM_IMAGE)
    .entrypoint([])
    .run_commands(
        'command -v python || ln -s "$(command -v python3)" /usr/local/bin/python',
        f'mkdir -p /opt/toolworlds && printf %s "$PYTHONPATH" > {VLLM_PYTHONPATH_FILE}',
    )
    .env({"HF_HOME": f"{MOUNT}/hf", "PYTHONPATH": ""})
)
conductor_image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub==2.5.0")


def _log(message: str) -> None:
    print(f"pair {datetime.datetime.now(datetime.UTC).strftime('%H:%M:%S')} {message}", flush=True)


def _i6pn_address() -> str:
    return socket.getaddrinfo("i6pn.modal.local", None, socket.AF_INET6)[0][4][0]


def _interface_of(address: str) -> str | None:
    """The interface that holds IPv6 ``address``, read from ``/proc/net/if_inet6``; ``None`` when no line names it."""
    packed = socket.inet_pton(socket.AF_INET6, address).hex()
    if not os.path.exists("/proc/net/if_inet6"):
        return None
    with open("/proc/net/if_inet6", encoding="ascii") as handle:
        for line in handle:
            fields = line.split()
            if fields and fields[0] == packed:
                return fields[-1]
    return None


def _placement() -> dict:
    address = _i6pn_address()
    return {
        "v6": address,
        "prefix": ":".join(address.split(":")[:3]),
        "network": ":".join(address.split(":")[:2]),
        "interface": _interface_of(address),
        "host": socket.gethostname(),
        "region": os.environ.get("MODAL_REGION"),
        "cloud": os.environ.get("MODAL_CLOUD_PROVIDER"),
    }


def _nccl_env(placement: dict) -> dict[str, str]:
    """NCCL over i6pn with its socket transport, Halo's recipe for containers with no fabric between them (the images'
    aws-ofi-nccl otherwise takes libfabric's tcp provider on the container's IPv4 NIC, which no other container
    reaches); a host id of its own, so two containers on one machine are not taken for one host."""
    env = {
        "NCCL_NET": "Socket",
        "NCCL_IB_DISABLE": "1",
        # One socket on one thread moved the 8 GB push at about 150 MB/s over i6pn (55 s a step against 4 s on HF).
        "NCCL_SOCKET_NTHREADS": "4",
        "NCCL_NSOCKS_PERTHREAD": "4",
        "NCCL_SOCKET_FAMILY": "AF_INET6",
        "NCCL_HOSTID": f"{placement['host']}-{placement['v6']}",
        "NCCL_DEBUG": "INFO",
        "NCCL_DEBUG_SUBSYS": "INIT,NET",
    }
    if placement["interface"]:
        env["NCCL_SOCKET_IFNAME"] = f"={placement['interface']}"
    return env


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(1 << 16):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        try:
            if writer.can_write_eof():
                writer.write_eof()
        except OSError:
            pass


def _relay_handler(target):
    """A connection handler that joins each accepted connection to a new one to ``target()``, a (host, port)."""

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            host, port = await asyncio.to_thread(target)  # a target may read the Dict, a blocking call
            upstream_reader, upstream_writer = await asyncio.open_connection(host, port)
        except (OSError, KeyError) as exc:
            _log(f"relay: no connection to the target ({exc!r})")
            writer.close()
            return
        await asyncio.gather(_pipe(reader, upstream_writer), _pipe(upstream_reader, writer))
        writer.close()
        upstream_writer.close()

    return handle


def _start_relays(relays: list[tuple[str, int, object]]) -> None:
    """Serve each (listen host, listen port, target) relay from one event loop in a daemon thread; returns once all
    listen."""
    listening = threading.Event()

    async def serve() -> None:
        for host, port, target in relays:
            await asyncio.start_server(_relay_handler(target), host, port)
        listening.set()
        await asyncio.Event().wait()

    threading.Thread(target=asyncio.run, args=(serve(),), daemon=True).start()
    if not listening.wait(30):
        raise RuntimeError("the relays did not start listening within 30 s")


def _beat(store: modal.Dict, key: str) -> None:
    def run() -> None:
        while True:
            store[key] = time.time()
            time.sleep(HEARTBEAT_SECONDS)

    threading.Thread(target=run, daemon=True).start()


def _released(store: modal.Dict, run_id: str, started: float, spec: dict) -> str | None:
    """Why the server should stop now, or ``None``: the conductor's release, a trainer heartbeat older than
    ``spec["stale_seconds"]``, or no heartbeat ``spec["trainer_grace_seconds"]`` after the server started."""
    if store.get(f"{run_id}:release"):
        return "released by the conductor"
    beat = store.get(f"{run_id}:heartbeat")
    if beat is None:
        return "no trainer heartbeat" if time.time() - started > spec["trainer_grace_seconds"] else None
    return f"trainer heartbeat {time.time() - beat:.0f} s old" if time.time() - beat > spec["stale_seconds"] else None


def _tee(proc: subprocess.Popen, path: str) -> threading.Thread:
    """Copy the process's output to this container's log and to ``path``."""

    def run() -> None:
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            for line in proc.stdout:
                sys.stdout.write(line)
                handle.write(line)
                handle.flush()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread


def _commit_every(seconds: int, stop: threading.Event) -> None:
    def run() -> None:
        while not stop.wait(seconds):
            volume.commit()

    threading.Thread(target=run, daemon=True).start()


def _host_memory_used_mib() -> int:
    with open("/proc/meminfo", encoding="ascii") as handle:
        fields = {line.split(":")[0]: int(line.split()[1]) for line in handle}
    return (fields["MemTotal"] - fields["MemAvailable"]) // 1024


def _memory_lines(stop: threading.Event, path: str, peaks: dict) -> None:
    """Every 30 s, the GPU memory line of the Hugging Face jobs and one of host memory, to this container's log and to
    ``path``; ``peaks`` keeps the largest of each, for the cost of the CPU side."""

    def run() -> None:
        while not stop.wait(30):
            used = subprocess.run(
                ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
            ).stdout.strip()
            host = _host_memory_used_mib()
            clock = datetime.datetime.now(datetime.UTC).strftime("%H:%M:%S")
            if used.isdigit():
                peaks["gpu_mem_used_mib"] = max(peaks.get("gpu_mem_used_mib", 0), int(used))
            peaks["host_mem_used_mib"] = max(peaks.get("host_mem_used_mib", 0), host)
            lines = f"gpu_mem_used_mib {clock} {used}\nhost_mem_used_mib {clock} {host}\n"
            print(lines, end="", flush=True)
            with open(path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(lines)

    threading.Thread(target=run, daemon=True).start()


def _stop(proc: subprocess.Popen) -> int:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(90)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    return proc.returncode


def _vllm_env() -> dict[str, str]:
    with open(VLLM_PYTHONPATH_FILE, encoding="utf-8") as handle:
        return {**os.environ, "PYTHONPATH": handle.read()}


def _install_checkout() -> None:
    """Replace the image's ``/workspace`` with the uploaded checkout."""
    for entry in os.listdir("/workspace"):
        path = os.path.join("/workspace", entry)
        shutil.rmtree(path) if os.path.isdir(path) and not os.path.islink(path) else os.remove(path)
    with tarfile.open(CHECKOUT_ARCHIVE) as archive:
        archive.extractall("/workspace", filter="data")
    os.chdir("/workspace")


def _http_status(url: str, timeout: float = 30) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as reply:
            return reply.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError):
        return 0


def _wait_for(store: modal.Dict, key: str, seconds: float):
    """The value of ``key`` in ``store`` once it is set, or ``None`` after ``seconds``."""
    deadline = time.time() + seconds
    while time.time() < deadline:
        if (value := store.get(key)) is not None:
            return value
        time.sleep(2)
    return None


def _chosen(store: modal.Dict, spec: dict, kind: str) -> bool:
    """Whether the conductor picked this candidate (``go``); a candidate it dropped, or that heard nothing within
    ``spec["selection_seconds"]``, ends before any work."""
    verdict = _wait_for(store, f"{spec['run_id']}:verdict:{spec['candidate']}", spec["selection_seconds"])
    _log(f"{kind} candidate {spec['candidate']}: {verdict or 'no verdict'}")
    return verdict == "go"


def _reachable(placement: dict, seconds: float) -> bool:
    """Whether a TCP connect over i6pn reaches ``placement``'s server relay port within ``seconds``."""
    try:
        socket.create_connection((placement["v6"], SERVER_RELAY_PORT), timeout=seconds).close()
        return True
    except OSError:
        return False


def _server_side(spec: dict, command: list[str], env: dict[str, str], log_path: str) -> dict:
    """The server's half: relay vLLM's port out over i6pn and the trainer's store in, publish the placement as a
    candidate, and once chosen run ``command`` until it exits or the trainer is gone."""
    run_id, started = spec["run_id"], time.time()
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    placement = _placement()

    def trainer_store() -> tuple[str, int]:
        return store[f"{run_id}:trainer"]["v6"], GROUP_RELAY_PORT

    _start_relays(
        [
            ("::", SERVER_RELAY_PORT, lambda: ("127.0.0.1", SERVER_PORT)),
            ("127.0.0.1", GROUP_PORT, trainer_store),
        ]
    )
    store[f"{run_id}:candidate:{spec['candidate']}"] = placement
    _log(f"server candidate {spec['candidate']} placement {placement}")
    if not _chosen(store, spec, "server"):
        return {"placement": placement, "dropped": True, "seconds": round(time.time() - started, 1)}
    store[f"{run_id}:server"] = placement
    started = time.time()
    stop, peaks = threading.Event(), {}
    if spec.get("gpu", True):
        _memory_lines(stop, log_path, peaks)
    _log(f"server launch: {shlex.join(command)}")
    proc = subprocess.Popen(
        command, env={**env, **_nccl_env(placement)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    _tee(proc, log_path)
    reason = None
    while reason is None:
        time.sleep(10)
        reason = "the server process exited" if proc.poll() is not None else _released(store, run_id, started, spec)
    stop.set()
    _log(f"server stops: {reason}")
    code = _stop(proc)
    seconds = round(time.time() - started, 1)
    return {"placement": placement, "reason": reason, "returncode": code, "seconds": seconds, **peaks}


@app.function(
    image=vllm_image,
    gpu=GPU,
    i6pn=True,
    timeout=MAX_TIMEOUT,
    scaledown_window=2,
    single_use_containers=True,
    volumes={MOUNT: volume},
    **SERVER_RESOURCES,
)
def server(spec: dict) -> dict:
    """The rollout server: ``spec["vllm_command"]`` (Hugging Face's launch) with the image's own environment."""
    os.makedirs(f"{MOUNT}/runs/{spec['run_id']}", exist_ok=True)
    env = {**_vllm_env(), "VLLM_SERVER_DEV_MODE": "1"}
    result = _server_side(spec, spec["vllm_command"], env, f"{MOUNT}/runs/{spec['run_id']}/server.log")
    volume.commit()
    return result


def _trainer_side(spec: dict) -> tuple[modal.Dict, dict, dict] | None:
    """The trainer's half before its work: publish the placement as a candidate, report which server candidates it
    reaches over i6pn until the conductor's verdict, and once chosen beat, relay the server in and the store out. Returns the store,
    this placement and the server's, or ``None`` when dropped."""
    run_id = spec["run_id"]
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    placement = _placement()
    store[f"{run_id}:candidate:{spec['candidate']}"] = placement
    _log(f"trainer candidate {spec['candidate']} placement {placement}")
    tested, routes, deadline = set(), [], time.time() + spec["selection_seconds"]
    while (verdict := store.get(f"{run_id}:verdict:{spec['candidate']}")) is None and time.time() < deadline:
        for name, where in (store.get(f"{run_id}:servers") or {}).items():
            if name not in tested:
                tested.add(name)
                if _reachable(where, 5):
                    routes.append(name)
                    store[f"{run_id}:routes:{spec['candidate']}"] = routes
        time.sleep(3)
    _log(f"trainer candidate {spec['candidate']}: {verdict or 'no verdict'}; routes {routes}")
    if verdict != "go":
        return None
    store[f"{run_id}:trainer"] = placement
    _beat(store, f"{run_id}:heartbeat")
    server_placement = store[f"{run_id}:server"]
    _log(f"trainer placement {placement}; server {server_placement}")
    _start_relays(
        [
            ("127.0.0.1", SERVER_PORT, lambda: (server_placement["v6"], SERVER_RELAY_PORT)),
            ("::", GROUP_RELAY_PORT, lambda: ("127.0.0.1", GROUP_PORT)),
        ]
    )
    return store, placement, server_placement


@app.function(
    image=halo_image,
    gpu=GPU,
    i6pn=True,
    timeout=MAX_TIMEOUT,
    scaledown_window=2,
    single_use_containers=True,
    volumes={MOUNT: volume},
    secrets=[judge_secret],
    **TRAINER_RESOURCES,
)
def trainer(spec: dict) -> dict:
    """The trainer: ``hf_job_entry.sh <kind> <config> /mnt/halo/runs/<run id>`` on the uploaded checkout, after the
    server answers ``/health`` through the relay; a candidate the conductor drops ends at once."""
    started = time.time()
    run_id = spec["run_id"]
    side = _trainer_side(spec)
    if side is None:
        return {"dropped": True, "seconds": round(time.time() - started, 1)}
    _, placement, server_placement = side
    started = time.time()
    if not _reachable(server_placement, 30):
        return {"error": "the chosen server is not reachable over i6pn", "placement": placement}
    _install_checkout()
    out = f"{MOUNT}/runs/{run_id}"
    os.makedirs(out, exist_ok=True)
    while _http_status(f"{SERVER_URL}/health") != 200:
        if time.time() - started > spec["server_ready_seconds"]:
            return {"error": "the server did not answer /health in time", "placement": placement}
        time.sleep(10)
    ready = round(time.time() - started, 1)
    _log(f"server healthy through the relay after {ready} s")
    env = {
        **os.environ,
        **_nccl_env(placement),
        "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
        "TOOLWORLDS_COMMIT": spec["commit"],
        "TOOLWORLDS_SERVER_URL": SERVER_URL,
        "TOOLWORLDS_ROWS": spec["rows"],
        "TOOLWORLDS_ROWS_SHA256": spec["rows_sha256"],
    }
    command = ["bash", "scripts/environments/training/hf_job_entry.sh", spec["kind"], spec["config"], out]
    _log(f"trainer launch: {shlex.join(command)}")
    stop, peaks = threading.Event(), {}
    _commit_every(120, stop)
    _memory_lines(stop, f"{out}/trainer-memory.log", peaks)
    proc = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tee = _tee(proc, f"{out}/job.log")
    try:
        code = proc.wait()
        tee.join(60)
    finally:
        _stop(proc)
        stop.set()
        volume.commit()
    return {
        "placement": placement,
        "server_ready_seconds": ready,
        "returncode": code,
        "seconds": round(time.time() - started, 1),
        **peaks,
    }


def _sync_to_bucket(run_id: str) -> dict:
    """Copy ``runs/<run id>`` of the Volume into the private bucket's ``runs/<run id>``; refuses a public bucket. Runs
    in the conductor's image, whose ``huggingface_hub`` has the bucket API."""
    api = HfApi()
    bucket_id = f"{api.whoami()['name']}/toolworlds-runs"
    if not api.bucket_info(bucket_id).private:
        raise RuntimeError(f"bucket {bucket_id} is public: refusing to copy outputs into it")
    volume.reload()
    source = f"{MOUNT}/runs/{run_id}"
    files = [os.path.join(root, name) for root, _, names in os.walk(source) for name in names]
    api.sync_bucket(source, f"hf://buckets/{bucket_id}/runs/{run_id}", quiet=True)
    return {"bucket": f"hf://buckets/{bucket_id}/runs/{run_id}", "files": len(files)}


def _select_pair(spec: dict, server_function: modal.Function, trainer_function: modal.Function) -> dict:
    """Keep a pool of server and trainer candidates until a trainer reaches a server over i6pn, then keep that pair and
    end the rest. Modal pins no cloud and H200s land across regions and clouds, while i6pn joins only containers of
    one network, so the pair is found by trying routes. A candidate with no candidate of the other kind in its network
    (the first 32 bits of its i6pn address: candidates that shared them routed in every test) after
    ``spec["patience_seconds"]``, or not placed after ``spec["placement_seconds"]``, is replaced, up to
    ``spec["candidate_cap"]`` of each kind. Returns the calls, the placements and a log; ``server`` is ``None`` when
    the search found no route within ``spec["search_seconds"]``."""
    run_id = spec["run_id"]
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    functions = {"server": server_function, "trainer": trainer_function}
    calls, kinds, born, placed, log = {}, {}, {}, {}, []
    spawned = collections.Counter()

    def spawn(kind: str) -> None:
        if spawned[kind] < spec["candidate_cap"]:
            name = f"{kind[0]}{spawned[kind]}"
            spawned[kind] += 1
            calls[name], kinds[name], born[name] = (
                functions[kind].spawn({**spec, "candidate": name}),
                kind,
                time.time(),
            )

    def drop(name: str, why: str) -> None:
        store[f"{run_id}:verdict:{name}"] = "drop"
        calls.pop(name).cancel(terminate_containers=True)
        where = {k: placed[name].get(k) for k in ("region", "cloud", "prefix", "network")} if name in placed else {}
        log.append({"candidate": name, "end": why, "lived_seconds": round(time.time() - born[name]), **where})

    for kind, count in (("server", spec["server_candidates"]), ("trainer", spec["trainer_candidates"])):
        for _ in range(count):
            spawn(kind)
    started, deadline = time.time(), time.time() + spec["search_seconds"]
    while time.time() < deadline and calls:
        for name in calls.keys() - placed.keys():
            if (where := store.get(f"{run_id}:candidate:{name}")) is not None:
                placed[name] = {**where, "at": time.time()}
        store[f"{run_id}:servers"] = {n: placed[n] for n in calls if kinds[n] == "server" and n in placed}
        for name in [n for n in calls if kinds[n] == "trainer"]:
            servers = [s for s in store.get(f"{run_id}:routes:{name}") or [] if s in calls]
            if servers:
                pair = (servers[0], name)
                for other in [n for n in calls if n not in pair]:
                    drop(other, "another pair was kept")
                for chosen in pair:
                    store[f"{run_id}:verdict:{chosen}"] = "go"
                return {
                    "server": calls[pair[0]],
                    "trainer": calls[pair[1]],
                    "server_placement": placed[pair[0]],
                    "trainer_placement": placed[pair[1]],
                    "search_seconds": round(time.time() - started),
                    "spawned": dict(spawned),
                    "log": log,
                }
        now = time.time()
        for name in list(calls):
            other = [placed[n]["network"] for n in calls if kinds[n] != kinds[name] and n in placed]
            if name not in placed and now - born[name] > spec["placement_seconds"]:
                drop(name, "not placed")
                spawn(kinds[name])
            elif name in placed and now - placed[name]["at"] > spec["patience_seconds"]:
                if placed[name]["network"] not in other or now - placed[name]["at"] > 4 * spec["patience_seconds"]:
                    drop(name, "no route")
                    spawn(kinds[name])
        time.sleep(3)
    for name in list(calls):
        drop(name, "search ended")
    return {"server": None, "search_seconds": round(time.time() - started), "spawned": dict(spawned), "log": log}


@app.function(image=conductor_image, volumes={MOUNT: volume}, secrets=[hf_secret], timeout=MAX_TIMEOUT)
def conductor(spec: dict) -> dict:
    """Start the server, then the trainer beside it; release the server when the trainer ends; copy the outputs."""
    run_id, started = spec["run_id"], datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    result = {"run_id": run_id, "app_id": spec["app_id"], "started_utc": started}
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    pair = _select_pair(
        spec,
        server.with_options(timeout=int(spec["server_minutes"] * 60)),
        trainer.with_options(timeout=int(spec["trainer_minutes"] * 60)),
    )
    result["search"] = {k: pair[k] for k in ("search_seconds", "spawned", "log")}
    if pair["server"] is None:
        return {**result, "error": "no trainer reached a server within the search"}
    server_call, trainer_call = pair["server"], pair["trainer"]
    result.update(
        server_call=server_call.object_id,
        trainer_call=trainer_call.object_id,
        server_placement=pair["server_placement"],
        trainer_placement=pair["trainer_placement"],
    )
    store[f"{run_id}:calls"] = {"server": server_call.object_id, "trainer": trainer_call.object_id}
    _log(f"pair: server {server_call.object_id}, trainer {trainer_call.object_id}")
    try:
        result["trainer"] = trainer_call.get()
    except Exception as exc:  # a cancelled, failed or timed-out trainer still releases its server
        result["trainer"] = {"error": repr(exc)}
    finally:
        store[f"{run_id}:release"] = True
    try:
        result["server"] = server_call.get(timeout=300)
    except Exception as exc:
        server_call.cancel(terminate_containers=True)
        result["server"] = {"error": repr(exc)}
    result["ended_utc"] = datetime.datetime.now(datetime.UTC).isoformat()
    result["bucket"] = _sync_to_bucket(run_id)
    with open(f"{MOUNT}/runs/{run_id}/result.json", "w", encoding="utf-8") as handle:
        json.dump(result, handle)
    volume.commit()
    return result


@app.function(image=conductor_image, volumes={MOUNT: volume}, timeout=600)
def read_outputs(run_id: str) -> dict[str, str]:
    """``result.json``, ``job.log`` and ``server.log`` of a run, from the Volume."""
    volume.reload()
    files = {}
    for name in ("result.json", "job.log", "server.log"):
        path = f"{MOUNT}/runs/{run_id}/{name}"
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as handle:
                files[name] = handle.read()
    return files


def _append_run_log(line: dict) -> None:
    with open(RUN_LOG, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")


def _keep_outputs(run_id: str, files: dict[str, str]) -> None:
    folder = os.path.join("competition", "runs", run_id)
    os.makedirs(folder, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)


def _seed_of(config: str) -> int | None:
    with open(config, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("seed:"):
                return int(line.split("#")[0].split(":")[1])
    return None


@app.local_entrypoint()
def pair(
    stage: str,
    label: str,
    config: str,
    kind: str = "pilot",
    trainer_minutes: float = 160,
    server_minutes: float = 170,
    search_minutes: int = 30,
    candidate_cap: int = 16,
) -> None:
    """Launch one pair under a run id of its own; the launch line goes into the run log before the conductor starts,
    the record line when it returns."""
    if os.environ.get("TOOLWORLDS_PAIR_LABEL") != label:
        raise SystemExit("set TOOLWORLDS_PAIR_LABEL to --label, so the app has a name of its own")
    if not os.path.exists(config):
        raise SystemExit(f"no config {config}")
    started = datetime.datetime.now(datetime.UTC)
    run_id = f"{stage}-{label}-{started.strftime('%Y%m%dT%H%M%SZ')}"
    spec = {
        "run_id": run_id,
        "config": config,
        "kind": kind,
        "commit": COMMIT,
        "rows": ROWS,
        "rows_sha256": ROWS_SHA256,
        "vllm_command": hf.VLLM_SERVE,
        "trainer_minutes": trainer_minutes,
        "server_minutes": server_minutes,
        "app_id": app.app_id,
        "server_candidates": 3,
        "trainer_candidates": 4,
        "candidate_cap": candidate_cap,
        "patience_seconds": 60,
        "placement_seconds": 300,
        "search_seconds": search_minutes * 60,
        "selection_seconds": search_minutes * 60 + 300,
        "server_ready_seconds": 1800,
        "stale_seconds": 300,
        "trainer_grace_seconds": 3600,
    }
    launch = {
        "run_id": run_id,
        "stage": stage,
        "kind": f"modal-pair-{kind}",
        "commit": COMMIT,
        "config": config,
        "seed": _seed_of(config),
        "command": "TOOLWORLDS_PAIR_LABEL={} {}MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal {}".format(
            label,
            f"TOOLWORLDS_JUDGE_KEY={os.environ['TOOLWORLDS_JUDGE_KEY']} " if JUDGE_SECRET_NAMES else "",
            " ".join(sys.argv[1:]),
        ),
        "platform": "modal",
        "workspace": "chanjoongx-halo",
        "app_name": app.name,
        "app_id": app.app_id,
        "gpu": {"trainer": GPU, "server": GPU},
        "resources": {"trainer": TRAINER_RESOURCES, "server": SERVER_RESOURCES},
        "image": {"trainer": TRAINER_IMAGE, "server": VLLM_IMAGE},
        "vllm_command": shlex.join(hf.VLLM_SERVE),
        "rows": f"{ROWS} (sha256 {ROWS_SHA256})",
        "timeouts_minutes": {"trainer": trainer_minutes, "server": server_minutes},
        "pair_search": {"minutes": search_minutes, "candidate_cap": candidate_cap, "pool": "3 servers, 4 trainers"},
        "trainer_secrets": JUDGE_SECRET_NAMES,
        "outputs": f"halo-toolworlds:/runs/{run_id}, then hf://buckets/chanjoongx/toolworlds-runs/runs/{run_id}",
        "started_utc": started.isoformat(timespec="seconds"),
        "status": "launched",
    }
    _append_run_log(launch)
    print(f"run {run_id}, app {app.app_id}; launch line written: commit and push it now", flush=True)
    result = conductor.remote(spec)
    _record(run_id, result)


def _record(run_id: str, result: dict) -> None:
    files = read_outputs.remote(run_id)
    _keep_outputs(run_id, {name: text for name, text in files.items() if name != "result.json"})
    _append_run_log({"run_id": run_id, "status": "ended", "platform": "modal", **result})
    print(json.dumps(result)[:2000])


@app.local_entrypoint()
def record(run_id: str) -> None:
    """The record line of a pair whose launcher was cut off: read ``result.json`` and the logs from the Volume."""
    files = read_outputs.remote(run_id)
    if "result.json" not in files:
        raise SystemExit(f"{run_id} has no result.json yet: is its conductor still running?")
    _record(run_id, json.loads(files["result.json"]))


# The network test: the same placement, relays and release on CPU containers of both images, with a stand-in for vLLM
# (an HTTP server on the vLLM port) and for the store (a line echoed on the group port).


def _echo_server(host: str, port: int) -> None:
    def run() -> None:
        with socket.create_server((host, port)) as listener:
            while True:
                conn, _ = listener.accept()
                with conn:
                    conn.sendall(b"store:" + conn.recv(64))

    threading.Thread(target=run, daemon=True).start()


@app.function(
    image=vllm_image, i6pn=True, cpu=1.0, memory=2048, timeout=1800, scaledown_window=2, single_use_containers=True
)
def net_server(spec: dict) -> dict:
    run_id = spec["run_id"]
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    command = ["python3", "-m", "http.server", str(SERVER_PORT), "--bind", "127.0.0.1"]

    def store_check() -> None:
        trainer_placement = _wait_for(store, f"{run_id}:trainer", 1500)
        time.sleep(5)
        try:
            with socket.create_connection(("127.0.0.1", GROUP_PORT), timeout=20) as conn:
                conn.sendall(b"hello")
                store[f"{run_id}:store_check"] = conn.recv(64).decode()
        except OSError as exc:
            store[f"{run_id}:store_check"] = f"failed: {exc!r} (trainer {trainer_placement})"

    threading.Thread(target=store_check, daemon=True).start()
    os.makedirs("/tmp/net", exist_ok=True)
    return _server_side({**spec, "gpu": False}, command, _vllm_env(), "/tmp/net/server.log")


@app.function(
    image=halo_image, i6pn=True, cpu=1.0, memory=2048, timeout=1800, scaledown_window=2, single_use_containers=True
)
def net_trainer(spec: dict) -> dict:
    run_id = spec["run_id"]
    _echo_server("127.0.0.1", GROUP_PORT)
    side = _trainer_side(spec)
    if side is None:
        return {"dropped": True}
    store, _, server_placement = side
    checks = {"i6pn_connect": _reachable(server_placement, 30), "http_through_relay": _http_status(f"{SERVER_URL}/")}
    store[f"{run_id}:trainer_checks"] = checks
    time.sleep(1500)
    return checks


@app.function(image=conductor_image, timeout=3600)
def net_conductor(spec: dict) -> dict:
    """The pair's selection, relays and release on stand-ins: an HTTP server for vLLM and an echo for the store."""
    run_id = spec["run_id"]
    store = modal.Dict.from_name(PAIRS_DICT, create_if_missing=True)
    gpu = {"gpu": GPU} if spec["gpu"] else {}
    pair = _select_pair(spec, net_server.with_options(**gpu), net_trainer.with_options(**gpu))
    search = {k: pair[k] for k in ("search_seconds", "spawned", "log")}
    if pair["server"] is None:
        return {"error": "no pair", **search}
    checks = _wait_for(store, f"{run_id}:trainer_checks", 300)
    store_check = _wait_for(store, f"{run_id}:store_check", 120)
    cancelled = time.time()
    pair["trainer"].cancel(terminate_containers=True)
    try:
        server_result = pair["server"].get(timeout=900)
    except Exception as exc:
        server_result = {"error": repr(exc)}
    return {
        **search,
        "server_placement": pair["server_placement"],
        "trainer_placement": pair["trainer_placement"],
        "trainer_checks": checks,
        "store_check_from_server": store_check,
        "server": server_result,
        "server_exit_after_cancel_seconds": round(time.time() - cancelled, 1),
    }


@app.local_entrypoint()
def nettest(
    stage: str,
    gpu: bool = False,
    stale_seconds: int = 90,
    search_minutes: int = 20,
    candidate_cap: int = 12,
) -> None:
    started = datetime.datetime.now(datetime.UTC)
    run_id = f"{stage}-nettest-{started.strftime('%Y%m%dT%H%M%SZ')}"
    spec = {
        "run_id": run_id,
        "gpu": gpu,
        "stale_seconds": stale_seconds,
        "trainer_grace_seconds": 900,
        "server_candidates": 3,
        "trainer_candidates": 4,
        "candidate_cap": candidate_cap,
        "patience_seconds": 60,
        "placement_seconds": 300,
        "search_seconds": search_minutes * 60,
        "selection_seconds": search_minutes * 60 + 300,
    }
    print(f"run {run_id}, app {app.app_id}", flush=True)
    result = net_conductor.remote(spec)
    print(json.dumps(result, indent=1)[:6000])
    _append_run_log(
        {
            "run_id": run_id,
            "stage": stage,
            "kind": "modal-pair-nettest",
            "commit": COMMIT,
            "command": "TOOLWORLDS_PAIR_LABEL=nettest MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal "
            + " ".join(sys.argv[1:]),
            "platform": "modal",
            "workspace": "chanjoongx-halo",
            "app_name": app.name,
            "app_id": app.app_id,
            "gpu": GPU if gpu else None,
            "started_utc": started.isoformat(timespec="seconds"),
            "ended_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "result": result,
        }
    )


# The placement probe: short H200 containers that report where they landed, unpinned and pinned to a cloud, to learn
# how a server and a trainer can share a cloud and a region (i6pn's reach).


@app.function(image=conductor_image, gpu=GPU, i6pn=True, cpu=1.0, memory=2048, timeout=300, single_use_containers=True)
def probe(cloud: str) -> dict:
    return {"asked": cloud, **_placement()}


@app.local_entrypoint()
def placements(
    stage: str, unpinned: int = 4, clouds: str = "aws,oci", per_cloud: int = 2, wait_seconds: int = 240
) -> None:
    started = datetime.datetime.now(datetime.UTC)
    run_id = f"{stage}-placements-{started.strftime('%Y%m%dT%H%M%SZ')}"
    print(f"run {run_id}, app {app.app_id}", flush=True)
    calls = [("auto", probe.spawn("auto")) for _ in range(unpinned)]
    for cloud in filter(None, clouds.split(",")):
        try:
            pinned = probe.with_options(cloud=cloud)
            calls += [(cloud, pinned.spawn(cloud)) for _ in range(per_cloud)]
        except Exception as exc:
            calls.append((cloud, repr(exc)))
    deadline, results = time.time() + wait_seconds, []
    for asked, call in calls:
        if isinstance(call, str):
            results.append({"asked": asked, "error": call})
            continue
        try:
            results.append(call.get(timeout=max(1, deadline - time.time())))
        except Exception as exc:
            call.cancel(terminate_containers=True)
            results.append({"asked": asked, "error": repr(exc)[:300]})
    for result in results:
        print(json.dumps({k: v for k, v in result.items() if k != "v6"}), flush=True)
    _append_run_log(
        {
            "run_id": run_id,
            "stage": stage,
            "kind": "modal-placement-probe",
            "commit": COMMIT,
            "command": "TOOLWORLDS_PAIR_LABEL=placements MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 modal "
            + " ".join(sys.argv[1:]),
            "platform": "modal",
            "workspace": "chanjoongx-halo",
            "app_name": app.name,
            "app_id": app.app_id,
            "gpu": GPU,
            "started_utc": started.isoformat(timespec="seconds"),
            "ended_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "result": [{k: v for k, v in r.items() if k != "v6"} for r in results],
        }
    )
