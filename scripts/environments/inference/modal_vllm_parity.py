"""vLLM's side of the ZeroGPU backend's parity checks, run in Halo's vLLM image on a CPU container: the source of the
hermes tool parser and of the chat message handling the backend copies, and the parser's reading of given replies.

    MODAL_PROFILE=halo TZ=KST-9 modal run -m scripts.environments.inference.modal_vllm_parity::source --stage 11b
    MODAL_PROFILE=halo TZ=KST-9 modal run -m scripts.environments.inference.modal_vllm_parity::parse \\
        --cases <json file of reply texts> --out <json file> --stage 11b
"""

import datetime
import json
import os
import shlex
import subprocess
import sys

import modal

from scripts.environments.inference.modal_toolworlds import COMMIT, MOUNT, RUN_LOG, _vllm_env, vllm_image, volume

# The model repo as staged and published, with the tokenizer files the ZeroGPU Space carries.
TOKENIZER_DIR = f"{MOUNT}/hub/staged/b3/toolworlds-qwen3-4b-lora"

app = modal.App("toolworlds-vllm-parity")


def _vllm_python(code: str) -> str:
    """Run ``code`` with the image's vLLM interpreter and environment; returns its output."""
    done = subprocess.run(
        ["/usr/bin/python3", "-c", code], capture_output=True, text=True, timeout=600, env=_vllm_env()
    )
    return done.stdout + done.stderr


@app.function(image=vllm_image, volumes={MOUNT: volume}, cpu=2, memory=8192, timeout=900)
def vllm_source() -> str:
    return _vllm_python(
        """
import importlib, inspect, pathlib, re, vllm
root = pathlib.Path(vllm.__file__).parent
def find(cls):
    for path in root.rglob("*.py"):
        if f"class {cls}(" in path.read_text(errors="ignore"):
            return ".".join(("vllm",) + path.relative_to(root).with_suffix("").parts)
print("vllm", vllm.__version__)
for cls in ("Hermes2ProToolParser", "ChatCompletionRequest"):
    print("module of", cls, ":", find(cls))
P = importlib.import_module(find("Hermes2ProToolParser")).Hermes2ProToolParser
for name in ("__init__", "adjust_request", "extract_tool_calls"):
    if hasattr(P, name):
        print("#####", name); print(inspect.getsource(getattr(P, name)))
from transformers import AutoTokenizer
parser = P(AutoTokenizer.from_pretrained("""
        + repr(TOKENIZER_DIR)
        + """))
print("##### start token", repr(parser.tool_call_start_token), "end token", repr(parser.tool_call_end_token))
print("##### regex", repr(parser.tool_call_regex.pattern), parser.tool_call_regex.flags)
skip = ("tool_parsers", "tokenizers", "parser", "anthropic", "mcp", "responses", "reasoning")
for path in sorted(root.rglob("*.py")):
    if any(part in skip for part in path.relative_to(root).parts):
        continue
    lines = path.read_text(errors="ignore").splitlines()
    for n, line in enumerate(lines):
        if "json.loads" in line and any("arguments" in near for near in lines[max(0, n - 4) : n + 1]):
            print("#####", path.relative_to(root), n + 1)
            print(chr(10).join(lines[max(0, n - 12) : n + 6]))
"""
    )


@app.function(image=vllm_image, volumes={MOUNT: volume}, cpu=2, memory=8192, timeout=900)
def vllm_parse(cases: list[str]) -> list[dict]:
    code = f"""
import json
from transformers import AutoTokenizer
from vllm.tool_parsers.hermes_tool_parser import Hermes2ProToolParser
from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest
tokenizer = AutoTokenizer.from_pretrained({TOKENIZER_DIR!r})
parser = Hermes2ProToolParser(tokenizer)
request = ChatCompletionRequest(model="policy", messages=[{{"role": "user", "content": "x"}}], tools=[
    {{"type": "function", "function": {{"name": "f", "parameters": {{"type": "object", "properties": {{}}}}}}}}])
out = []
for text in json.load(open("/tmp/cases.json")):
    info = parser.extract_tool_calls(text, request)
    out.append({{"tools_called": info.tools_called, "content": info.content,
                "calls": [[c.function.name, c.function.arguments] for c in info.tool_calls]}})
print("RESULT" + json.dumps(out))
"""
    with open("/tmp/cases.json", "w", encoding="utf-8") as handle:
        json.dump(cases, handle)
    output = _vllm_python(code)
    marker = output.rfind("RESULT")
    if marker < 0:
        raise RuntimeError(output[-3000:])
    return json.JSONDecoder().raw_decode(output[marker + len("RESULT") :])[0]


def _record(kind: str, started: datetime.datetime, extra: dict, stage: str) -> str:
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
def source(stage: str) -> None:
    started = datetime.datetime.now(datetime.UTC)
    text = vllm_source.remote()
    run_id = _record("vllm-source", started, {}, stage)
    _write(run_id, "vllm-source.txt", text)
    print(f"{len(text.splitlines())} lines in competition/runs/{run_id}/vllm-source.txt")


@app.local_entrypoint()
def parse(cases: str, out: str, stage: str) -> None:
    with open(cases, encoding="utf-8") as handle:
        texts = json.load(handle)
    started = datetime.datetime.now(datetime.UTC)
    result = vllm_parse.remote(texts)
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=0)
    _record("vllm-parse", started, {"cases": len(texts), "out": out}, stage)
    print(f"{len(result)} replies parsed by vLLM's hermes parser; written to {out}")


@app.function(image=vllm_image, volumes={MOUNT: volume}, cpu=2, memory=8192, timeout=1800)
def vllm_prompt_tokens(conversations: list[dict]) -> list[int]:
    """The token count of each conversation ({messages, tools}) rendered with the staged model repo's tokenizer files
    and chat template, with the generation prompt, as the ZeroGPU backend renders a turn."""
    with open("/tmp/conversations.json", "w", encoding="utf-8") as handle:
        json.dump(conversations, handle)
    code = f"""
import json
from transformers import AutoTokenizer
tokenizer = AutoTokenizer.from_pretrained({TOKENIZER_DIR!r})
counts = []
for item in json.load(open("/tmp/conversations.json")):
    text = tokenizer.apply_chat_template(item["messages"], tools=item["tools"], add_generation_prompt=True, tokenize=False)
    counts.append(len(tokenizer(text, add_special_tokens=False)["input_ids"]))
print("RESULT" + json.dumps(counts))
"""
    output = _vllm_python(code)
    marker = output.rfind("RESULT")
    if marker < 0:
        raise RuntimeError(output[-3000:])
    return json.JSONDecoder().raw_decode(output[marker + len("RESULT") :])[0]


@app.local_entrypoint()
def prompt_tokens(conversations: str, out: str, stage: str) -> None:
    with open(conversations, encoding="utf-8") as handle:
        items = json.load(handle)
    started = datetime.datetime.now(datetime.UTC)
    counts = vllm_prompt_tokens.remote(items)
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(counts, handle)
    _record("vllm-prompt-tokens", started, {"conversations": len(items), "out": out}, stage)
    print(f"{len(counts)} conversations counted; written to {out}")
