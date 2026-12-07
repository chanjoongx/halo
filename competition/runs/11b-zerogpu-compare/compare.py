"""The 10-task check of stage 11b: the same live tasks played on the Modal vLLM server and on ZeroGPU.

    python compare.py conversations <modal records.json> <conversations.json> <index.json>
    python compare.py report <modal records.json> <zerogpu check.json> <counts.json> <index.json> [turn seconds]

``conversations`` writes, for every turn the Modal side played, the request's messages (as the chat template reads
them) and tools, so the ZeroGPU backend's rendering can be counted in tokens and set against the prompt tokens vLLM
reported for that turn. ``report`` prints the verdicts side by side, the defect scan, timing, GPU seconds and the quota
reading of the decision rule.
"""

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "competition" / "space")]
from hermes import template_messages  # noqa: E402

from toolworlds.chat_episode import live_row  # noqa: E402
from toolworlds.prompt import tool_declarations  # noqa: E402
from toolworlds.rows import task_from_row  # noqa: E402
from toolworlds.vocabularies import VOCABULARIES  # noqa: E402

SIGNED_OUT_QUOTA_S = 120


def _tools(run: list) -> list[dict]:
    skin, kind, offset = run
    _, world, _ = task_from_row(live_row(skin, None if kind == "drawn from the seed" else kind, int(offset)))
    return tool_declarations(VOCABULARIES[world.vocabulary])


def conversations(records_file: str, out: str, index_out: str) -> None:
    runs = json.loads(Path(records_file).read_text(encoding="utf-8"))["runs"]
    items, index = [], []
    for run in runs:
        tools = _tools(run["run"])
        for model, episode in run["models"].items():
            messages = episode["messages"]
            turn = 0
            for position, message in enumerate(messages):
                if message["role"] != "assistant":
                    continue
                items.append({"messages": template_messages(messages[:position]), "tools": tools})
                index.append([run["task_id"], model, turn, episode["turns"][turn]["prompt_tokens"]])
                turn += 1
    Path(out).write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    Path(index_out).write_text(json.dumps(index), encoding="utf-8")
    sys.stdout.write(f"{len(items)} turns from {len(runs)} runs\n")


def _defects(episode: dict) -> list[str]:
    """Signs of a broken backend in one episode: an error, a reply that kept a <tool_call> block unparsed, a call
    refused as unknown or with arguments that do not parse, a reply cut at the token limit."""
    found = []
    if episode.get("error"):
        found.append(f"error: {episode['error'][:80]}")
    for message in episode.get("messages") or []:
        if message["role"] == "assistant" and "<tool_call>" in (message.get("content") or ""):
            found.append("unparsed <tool_call> in a reply")
        if message["role"] == "tool" and (message.get("content") or "").startswith("Error: Unknown tool"):
            found.append("unknown tool called")
    if episode.get("ended") == "reply cut at the token limit":
        found.append("reply cut at the token limit")
    return found


def _verdict(episode: dict) -> str:
    verdict = episode.get("verdict") or {}
    success = "yes" if verdict.get("verified_success") else "no"
    return f"{success} ({episode.get('finish_status') or 'none'}, {len(episode.get('turns') or [])} turns)"


def report(records_file: str, check_file: str, counts_file: str, index_file: str, turn_seconds: str = "60") -> None:
    modal = json.loads(Path(records_file).read_text(encoding="utf-8"))
    check = json.loads(Path(check_file).read_text(encoding="utf-8"))
    counts = json.loads(Path(counts_file).read_text(encoding="utf-8"))
    index = json.loads(Path(index_file).read_text(encoding="utf-8"))
    zerogpu = {tuple(run["run"]): run for run in check["live"]}
    out = [
        "| Task | Kind | Base: Modal | Base: ZeroGPU | Released: Modal | Released: ZeroGPU | Defects |",
        "|---|---|---|---|---|---|---|",
    ]
    pair_gpu, pair_shortest, turn_gpu, play_modal, play_zero, first_answers, same = (
        [],
        [],
        [],
        [],
        [],
        [],
        {"base": 0, "released": 0},
    )
    for run in modal["runs"]:
        z = zerogpu[tuple(run["run"])]
        record = z["record"]
        defects = []
        for model in ("base", "released"):
            defects += [f"Modal {model}: {d}" for d in _defects(run["models"][model])]
            defects += [f"ZeroGPU {model}: {d}" for d in _defects(record["models"][model])]
            modal_ok = bool(run["models"][model]["verdict"]["verified_success"])
            zero_ok = bool((record["models"][model]["verdict"] or {}).get("verified_success"))
            same[model] += modal_ok == zero_ok
        out.append(
            f"| `{run['task_id']}` | {run['kind']} | {_verdict(run['models']['base'])} | "
            f"{_verdict(record['models']['base'])} | {_verdict(run['models']['released'])} | "
            f"{_verdict(record['models']['released'])} | {'; '.join(defects) or 'none'} |"
        )
        gpu = [s for model in ("base", "released") for s in record["models"][model]["gpu_seconds"]]
        pair_gpu.append(sum(gpu))
        pair_shortest.append(min(gpu) if gpu else 0.0)
        turn_gpu += gpu
        play_modal.append(run["play_seconds"])
        play_zero.append(record["play_seconds"])
        first_answers.append(z["first_answer_s"])
    tokens_same = sum(count == vllm for count, (_, _, _, vllm) in zip(counts, index, strict=True))
    differ = [(i, c, v) for c, i in zip(counts, index, strict=True) if c != i[3] for v in [i[3]]]
    limit = SIGNED_OUT_QUOTA_S - int(turn_seconds)
    fits = sum(total - shortest <= limit for total, shortest in zip(pair_gpu, pair_shortest, strict=True))
    out += [
        "",
        f"Same verified success on both backends: base {same['base']} of 10, released {same['released']} of 10.",
        f"Prompt tokens: the ZeroGPU rendering equals vLLM's count on {tokens_same} of {len(counts)} Modal turns.",
        *[f"  differs: {item} ours {count}" for item, count, _ in differ[:10]],
        f"Play seconds per pair: Modal (warm) median {statistics.median(play_modal):.1f}, mean "
        f"{statistics.fmean(play_modal):.1f}, max {max(play_modal):.1f}; ZeroGPU median "
        f"{statistics.median(play_zero):.1f}, mean {statistics.fmean(play_zero):.1f}, max {max(play_zero):.1f}.",
        f"GPU seconds per pair (ZeroGPU): median {statistics.median(pair_gpu):.1f}, mean "
        f"{statistics.fmean(pair_gpu):.1f}, min {min(pair_gpu):.1f}, max {max(pair_gpu):.1f}; per turn max "
        f"{max(turn_gpu):.1f}, mean {statistics.fmean(turn_gpu):.2f} over {len(turn_gpu)} calls.",
        f"First answer (ZeroGPU, warm Space): median {statistics.median(first_answers):.1f} s.",
        f"Quota rule (signed out, {SIGNED_OUT_QUOTA_S} s, duration {turn_seconds} s a call): a pair fits when its GPU "
        f"seconds before its last call are at most {limit} s, read conservatively as all its GPU seconds but its "
        f"shortest call: {fits} of 10 pairs fit; median pair "
        f"{statistics.median(pair_gpu):.1f} s.",
        f"Modal cold start before the runs: {modal['cold_start_s']} s.",
    ]
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    {"conversations": conversations, "report": report}[sys.argv[1]](*sys.argv[2:])
