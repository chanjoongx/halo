"""Run tau2-bench (text-v1, English) with our model as the agent: the agent is ``base`` or ``ours`` on the server of
``modal_tau2_server``; the user simulator, the communication judge and the NL-assertion judge are one pinned Nebius
model. Stage 10, evaluation only.

Keys go only into the child's environment: the server key from ``--server-key-file``, Modal's proxy headers from
``TAU2_PROXY_TOKEN`` (``tau2_proxy.py``) and ``NEBIUS_API_KEY`` from ``.env``. ``OPENAI_API_KEY`` is removed, so a
default left on OpenAI fails loudly. tau2 saves and logs every argument it passes to litellm, so the proxy headers are
not one of them: the child starts tau2's command line through ``TAU2_BOOT``, which adds them to litellm's calls to the
agent server (model ``hosted_vllm/...``) only, never to the Nebius simulator's or judges'. The tau2 clone carries one
patch (``competition/runs/10-tau2/tau2-config.patch``: the NL-assertion judge, which has no flag, set to the same Nebius
model). Prints the command and writes it to ``<save-to>.command.txt``.

    python -X utf8 -m scripts.environments.inference.run_tau2 --tau2 ../scratch/10/tau2-bench --model base \\
        --domain retail --trials 1 --save-to ../scratch/10/tau2-runs/base-retail [--task-ids 1 2 3]
"""

import argparse
import json
import os
import shlex
import subprocess

from scripts.environments.inference.tau2_proxy import proxy_headers
from scripts.environments.training.judge_route_probe import _env_file_value

SERVER = "https://chanjoongx-halo--toolworlds-tau2-serve.us-east.modal.run/v1"
NEBIUS = "https://api.tokenfactory.nebius.com/v1"
SIMULATOR = "nebius/moonshotai/Kimi-K3.1-Pro"
# tau2's default agent arguments (src/tau2/config.py, DEFAULT_LLM_ARGS_AGENT).
AGENT_ARGS = {"temperature": 0.0}
# Run in tau2's venv as ``python -c TAU2_BOOT <tau2 arguments>``: litellm's completion gains the proxy headers from
# TAU2_PROXY_HEADERS for the agent server's model, before tau2 imports it, then tau2's own command line runs.
TAU2_BOOT = """import json, os, sys
import litellm
headers = json.loads(os.environ.pop("TAU2_PROXY_HEADERS"))
plain = litellm.completion
def completion(model, *args, **kwargs):
    if str(model).startswith("hosted_vllm/"):
        kwargs["extra_headers"] = {**(kwargs.get("extra_headers") or {}), **headers}
    return plain(model, *args, **kwargs)
litellm.completion = completion
from tau2.cli import main
sys.argv[0] = "tau2"
main()
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tau2", required=True, help="the pinned tau2-bench clone with its venv")
    parser.add_argument(
        "--model",
        choices=("base", "ours", "mp"),
        required=True,
        help="the served model: base, ours (the released adapter) or mp",
    )
    parser.add_argument("--domain", choices=("retail", "airline"), required=True, help="the tau2-bench domain")
    parser.add_argument("--trials", type=int, required=True, help="trials per task")
    parser.add_argument("--save-to", required=True, help="where tau2 saves its results")
    parser.add_argument(
        "--task-ids", nargs="*", default=None, help="only these task ids (default: every task of the domain)"
    )
    parser.add_argument("--concurrency", type=int, default=16, help="conversations in flight")
    parser.add_argument(
        "--server-key-file", default="../scratch/10/tau2-server.key", help="file holding the vLLM server's API key"
    )
    args = parser.parse_args()
    with open(args.server_key_file, encoding="utf-8") as handle:
        server_key = handle.read().strip()
    env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "TAU2_PROXY_TOKEN")}
    env.update(
        {
            "HOSTED_VLLM_API_BASE": SERVER,
            "HOSTED_VLLM_API_KEY": server_key,
            "TAU2_PROXY_HEADERS": json.dumps(proxy_headers()),
            "NEBIUS_API_KEY": _env_file_value("NEBIUS_API_KEY"),
            "NEBIUS_API_BASE": NEBIUS,
            "PYTHONUTF8": "1",
        }
    )
    save_to = os.path.abspath(args.save_to)
    command = [
        os.path.join(args.tau2, ".venv", "Scripts" if os.name == "nt" else "bin", "python"),
        "-c", TAU2_BOOT,
        "run",
        "--benchmark", "text",
        "--language", "en",
        "--domain", args.domain,
        "--agent-llm", f"hosted_vllm/{args.model}",
        "--agent-llm-args", json.dumps(AGENT_ARGS),
        "--user-llm", SIMULATOR,
        "--communicate-judge", json.dumps({"model": SIMULATOR, "model_args": {}}),
        "--num-trials", str(args.trials),
        "--max-concurrency", str(args.concurrency),
        "--save-to", save_to,
    ]  # fmt: skip
    if args.task_ids:
        command += ["--task-ids", *args.task_ids]
    # tau2 refuses an output folder it did not create, so the command goes beside it.
    with open(f"{save_to}.command.txt", "w", encoding="utf-8", newline="\n") as handle:
        handle.write(shlex.join(command) + "\n")
    print(shlex.join(command), flush=True)
    raise SystemExit(subprocess.run(command, env=env, cwd=args.tau2, check=False).returncode)


if __name__ == "__main__":
    main()
