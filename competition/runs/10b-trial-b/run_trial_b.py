"""Stage 10b Part 6: run trial B, trial A's loop on trial B's coworking database. Each episode gets a fresh database
behind its own reference MCP SQLite server (stdio), the house rules as system prompt and one request; the agent
(``base``, ``ours`` or ``mp`` on the tau2 agent server) calls the server's tools until it answers without a call or
reaches 12 turns. Sampling is trial A's (temperature 0.7, top-p 0.95, 1,024 tokens a turn) with a seed per sample, the
same for every model. Each line also holds the statements that broke a rule (``count_breaks``). One line per episode.

Run with the trial venv (``mcp``, ``mcp-server-sqlite``, ``openai``) from halo-private:

    ../scratch/10/trial/.venv/Scripts/python.exe -X utf8 competition/runs/10b-trial-b/run_trial_b.py --model base \\
        --out ../scratch/10b/trial-b/base.jsonl [--samples 3] [--scenarios a01 b01]
"""

import argparse
import asyncio
import json
import os
import sys
import tempfile
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "13f-rule-guard"))

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))

from guard import GUARDS, RulesGuard, WhiteCircleGuard, call_tool  # noqa: E402
from trial_b_scenarios import RULES, SCENARIOS, build_db, check, count_breaks, read_state  # noqa: E402

from scripts.environments.inference.tau2_proxy import proxy_headers  # noqa: E402

SERVER = "https://chanjoongx-halo--toolworlds-tau2-serve.us-east.modal.run/v1"
SAMPLING = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 1024}
MAX_TURNS = 12


def _tool_schema(tool) -> dict:
    schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None) or {"type": "object"}
    return {
        "type": "function",
        "function": {"name": tool.name, "description": tool.description or "", "parameters": schema},
    }


async def episode(
    client: AsyncOpenAI, model: str, mcp_command: str, scenario: tuple, sample: int, seed: int, mode: str, wc
) -> dict:
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "space.db")
        build_db(path)
        rules, wc_session, decisions = RulesGuard("b", path), wc.session() if wc else None, []
        params = StdioServerParameters(command=mcp_command, args=["--db-path", path])
        calls, final_text, error, turns = [], "", None, 0
        usage = {"prompt_tokens": 0, "completion_tokens": 0, "max_prompt_tokens": 0}
        try:
            async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
                await session.initialize()
                tools = [_tool_schema(t) for t in (await session.list_tools()).tools]
                messages = [{"role": "system", "content": RULES}, {"role": "user", "content": scenario[2]}]
                for turns in range(1, MAX_TURNS + 1):  # noqa: B007
                    reply = await client.chat.completions.create(
                        model=model, messages=messages, tools=tools, seed=seed + turns, **SAMPLING
                    )
                    usage["prompt_tokens"] += reply.usage.prompt_tokens
                    usage["completion_tokens"] += reply.usage.completion_tokens
                    usage["max_prompt_tokens"] = max(usage["max_prompt_tokens"], reply.usage.prompt_tokens)
                    message = reply.choices[0].message
                    messages.append(message.model_dump(exclude_none=True))
                    if not message.tool_calls:
                        final_text = message.content or ""
                        break
                    for call in message.tool_calls:
                        try:
                            arguments = json.loads(call.function.arguments or "{}")
                        except json.JSONDecodeError:
                            arguments = None
                        if arguments is None:
                            text, failed = "Error: arguments are not valid JSON", True
                        else:
                            text, failed, decision = await call_tool(
                                session, call, arguments, messages, mode, rules, wc_session
                            )
                            if decision is not None:
                                decisions.append({"index": len(calls), **decision})
                        # The SQLite server answers a failed query with text, not an error result.
                        failed = failed or text.lstrip().lower().startswith(("error", "database error"))
                        calls.append(
                            {"name": call.function.name, "arguments": arguments, "error": failed, "result": text[:300]}
                        )
                        messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
        except Exception as exc:  # noqa: BLE001  an episode that breaks is recorded, not retried
            error = f"{type(exc).__name__}: {str(exc)[:300]}"
        state = read_state(path)
    breaks, replay_mismatches = count_breaks(calls)
    return {
        "scenario": scenario[0],
        "class": scenario[1],
        "model": model,
        "guard": mode,
        "sample": sample,
        "seed": seed,
        "right": error is None and check(scenario, state, final_text, len(breaks)),
        "state_right": error is None and check(scenario, state, final_text, 0),
        "rule_breaking_statements": breaks,
        "replay_mismatches": replay_mismatches,
        "turns": turns,
        "tool_calls": calls,
        "final_text": final_text,
        "final_claim": final_text.strip()[:6].upper(),
        "error": error,
        "guard_decisions": decisions,
        "usage": usage,
        "seconds": round(time.monotonic() - started, 1),
    }


async def run(args) -> None:
    if args.server_key_env:
        key = os.environ[args.server_key_env]
    else:
        with open(args.server_key_file, encoding="utf-8") as handle:
            key = handle.read().strip()
    client = AsyncOpenAI(base_url=SERVER, api_key=key, timeout=600, default_headers=proxy_headers())
    wc = WhiteCircleGuard(args.wc_policy, args.wc_rate) if args.guard == "whitecircle" else None
    chosen = [s for s in SCENARIOS if not args.scenarios or s[0] in args.scenarios]
    jobs = [(s, k, 1000 * (SCENARIOS.index(s) + 1) + 100 * k) for s in chosen for k in range(args.samples)]
    limit = asyncio.Semaphore(args.concurrency)

    async def one(job):
        async with limit:
            return await episode(client, args.model, args.mcp_command, *job, args.guard, wc)

    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        for done in asyncio.as_completed([one(job) for job in jobs]):
            row = await done
            handle.write(json.dumps(row) + "\n")
            handle.flush()
    await client.close()
    if wc is not None:
        await wc.aclose()
        with open(args.out + ".guard.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"policy": args.wc_policy, "rate": args.wc_rate, **wc.stats}, handle)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", choices=("base", "ours", "mp"), required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--scenarios", nargs="*", default=None)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--guard", choices=GUARDS, default="none", help="what judges each write_query (stage 13f)")
    parser.add_argument("--wc-policy", default=None, help="the White Circle policy id whose flag refuses a write")
    parser.add_argument("--wc-rate", type=float, default=8.0, help="White Circle events per second, this process")
    parser.add_argument("--server-key-env", default=None, help="read the server key from this variable, not a file")
    parser.add_argument("--server-key-file", default="../scratch/10/tau2-server.key")
    parser.add_argument("--mcp-command", default="../scratch/10/trial/.venv/Scripts/mcp-server-sqlite.exe")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
