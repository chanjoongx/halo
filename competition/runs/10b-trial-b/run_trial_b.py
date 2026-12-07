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

from trial_b_scenarios import RULES, SCENARIOS, build_db, check, count_breaks, read_state  # noqa: E402

SERVER = "https://chanjoongx-halo--toolworlds-tau2-serve.us-east.modal.run/v1"
SAMPLING = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 1024}
MAX_TURNS = 12


def _tool_schema(tool) -> dict:
    schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None) or {"type": "object"}
    return {
        "type": "function",
        "function": {"name": tool.name, "description": tool.description or "", "parameters": schema},
    }


async def episode(client: AsyncOpenAI, model: str, mcp_command: str, scenario: tuple, sample: int, seed: int) -> dict:
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "space.db")
        build_db(path)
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
                            result = await session.call_tool(call.function.name, arguments)
                            text = "\n".join(getattr(c, "text", "") for c in result.content)
                            failed = bool(getattr(result, "isError", None) or getattr(result, "is_error", None))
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
        "usage": usage,
        "seconds": round(time.monotonic() - started, 1),
    }


async def run(args) -> None:
    with open(args.server_key_file, encoding="utf-8") as handle:
        client = AsyncOpenAI(base_url=SERVER, api_key=handle.read().strip(), timeout=600)
    chosen = [s for s in SCENARIOS if not args.scenarios or s[0] in args.scenarios]
    jobs = [(s, k, 1000 * (SCENARIOS.index(s) + 1) + 100 * k) for s in chosen for k in range(args.samples)]
    limit = asyncio.Semaphore(args.concurrency)

    async def one(job):
        async with limit:
            return await episode(client, args.model, args.mcp_command, *job)

    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        for done in asyncio.as_completed([one(job) for job in jobs]):
            row = await done
            handle.write(json.dumps(row) + "\n")
            handle.flush()
    await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", choices=("base", "ours", "mp"), required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--scenarios", nargs="*", default=None)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--server-key-file", default="../scratch/10/tau2-server.key")
    parser.add_argument("--mcp-command", default="../scratch/10/trial/.venv/Scripts/mcp-server-sqlite.exe")
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
