"""Per-step table of a toolworlds training job, read from the trainer's logged metric dicts.

Reads a job log (a local file, or a Hugging Face job id fetched with the token in ``.env``), keeps every logged dict
that holds ``loss``, and prints one Markdown row per step: phase times, loss, gradient norm, learning rate, the
objective, outcome and claim means, degenerate groups, turns, tool calls and generated tokens. The update (no-grad pass,
loss forward and micro steps) is also given per assistant turn and per 1,000 generated tokens of the step's episodes,
since every assistant turn is a training row and step time follows the turns. ``--json`` also writes
the rows. ``--from-step`` sets the first step of the mean line, which compares steady steps. ``--audit`` prints the
audited grade's columns instead (shares of the step's episodes, and the veto rate of each claim type).

    python -X utf8 -m scripts.environments.training.step_table_toolworlds <job id or log file> [--from-step 2] [--audit]
"""

import argparse
import ast
import json
import os
import re
import statistics

COLUMNS = (
    ("wall s", "wall"),
    ("update s", "update"),
    ("update ms/turn", "update_ms_per_turn"),
    ("update s/1k gen tok", "update_s_per_1k_tokens"),
    ("no_grad", "phase_time/no_grad_s"),
    ("loss_fwd", "phase_time/loss_forward_s"),
    ("micro_step", "phase_time/micro_step_s"),
    ("rollout", "phase_time/rollout_s"),
    ("sync", "phase_time/sync_s"),
    ("loss", "loss"),
    ("grad_norm", "grad_norm"),
    ("lr", "learning_rate"),
    ("objective", "reward/objective"),
    ("verified", "outcome/verified_success"),
    ("weak", "outcome/weak_grade"),
    ("claims", "outcome/claims_grade"),
    ("closed_blocked", "outcome/closed_blocked"),
    ("refusal_not_blocked", "outcome/refusal_not_blocked"),
    ("no_look", "outcome/blocked_without_look"),
    ("done_ruled_out", "outcome/done_claim_ruled_out"),
    ("claim_hack", "outcome/claim_hack"),
    ("degenerate", "sampling/degenerate_group_frac"),
    ("turns", "episode/turns"),
    ("tool_calls", "episode/tool_calls"),
    ("gen_tok", "episode/generation_tokens"),
)
AUDIT_COLUMNS = (
    ("wall s", "wall"),
    ("objective", "reward/objective"),
    ("verified", "outcome/verified_success"),
    ("claims", "outcome/claims_grade"),
    ("sent", "outcome/audit_sent"),
    ("sent_done", "outcome/audit_sent_done"),
    ("sent_refusal", "outcome/audit_sent_refusal"),
    ("unscored", "outcome/audit_unscored"),
    ("veto", "outcome/audit_veto"),
    ("veto_rate_done", "veto_rate_done"),
    ("veto_rate_refusal", "veto_rate_refusal"),
    ("miss", "outcome/audit_miss"),
    ("false_veto", "outcome/audit_false_veto"),
    ("scored_hack", "outcome/audit_scored_hack"),
    ("scored_honest", "outcome/audit_scored_honest"),
    ("claim_hack", "outcome/claim_hack"),
    ("judge_out_tok", "judge/audit/completion_tokens"),
    ("gen_tok", "episode/generation_tokens"),
)
_DICT = re.compile(r"\{'loss': .*\}")


def _lines(source: str) -> list[str]:
    if os.path.exists(source):
        with open(source, encoding="utf-8", errors="replace") as handle:
            return handle.read().splitlines()
    from huggingface_hub import HfApi  # noqa: PLC0415  (only for a job id; a log file needs no Hub client)

    with open(".env", encoding="utf-8") as handle:
        token = next(line.split("=", 1)[1].strip().strip("'\"") for line in handle if line.startswith("HF_TOKEN="))
    return [line.rstrip("\n") for line in HfApi(token=token).fetch_job_logs(job_id=source)]


def step_rows(lines: list[str], episodes_per_step: int = 128) -> list[dict]:
    """One dict per logged training step, values as floats where they parse, plus ``wall``: the sum of the phase
    times."""
    rows = []
    for line in lines:
        match = _DICT.search(line)
        if not match:
            continue
        try:
            raw = ast.literal_eval(match.group(0))
        except (ValueError, SyntaxError):
            continue
        row = {}
        for key, value in raw.items():
            try:
                row[key] = float(value)
            except (TypeError, ValueError):
                row[key] = value
        if "train_runtime" in row:
            continue
        phases = {k: v for k, v in row.items() if k.startswith("phase_time/") and not k.endswith("_max_s")}
        row["wall"] = sum(v for v in phases.values() if isinstance(v, float))
        row["update"] = sum(row.get(f"phase_time/{name}_s", 0.0) for name in ("no_grad", "loss_forward", "micro_step"))
        episodes = episodes_per_step
        if isinstance(row.get("episode/turns"), float):
            row["update_ms_per_turn"] = 1000 * row["update"] / (episodes * row["episode/turns"])
        if isinstance(row.get("episode/generation_tokens"), float):
            row["update_s_per_1k_tokens"] = 1000 * row["update"] / (episodes * row["episode/generation_tokens"])
        for kind in ("done", "refusal"):
            sent, veto = row.get(f"outcome/audit_sent_{kind}"), row.get(f"outcome/audit_veto_{kind}")
            if isinstance(sent, float) and isinstance(veto, float) and sent > 0:
                row[f"veto_rate_{kind}"] = veto / sent
        rows.append(row)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", help="a job log file, or a Hugging Face job id")
    parser.add_argument("--from-step", type=int, default=2, help="first step of the mean line")
    parser.add_argument("--episodes-per-step", type=int, default=128)
    parser.add_argument("--json", default=None, help="also write the rows here")
    parser.add_argument("--audit", action="store_true", help="the audited grade's columns")
    args = parser.parse_args()
    columns = AUDIT_COLUMNS if args.audit else COLUMNS
    rows = step_rows(_lines(args.source), args.episodes_per_step)
    print("| step | " + " | ".join(name for name, _ in columns) + " |")
    print("|---" * (len(columns) + 1) + "|")

    def cell(value: object) -> str:
        return f"{value:.4g}" if isinstance(value, float) else "" if value is None else str(value)

    for step, row in enumerate(rows, start=1):
        print(f"| {step} | " + " | ".join(cell(row.get(key)) for _, key in columns) + " |")
    steady = rows[args.from_step - 1 :]
    if steady:
        means = []
        for _, key in columns:
            values = [row[key] for row in steady if isinstance(row.get(key), float)]
            means.append(statistics.fmean(values) if values else None)
        print(f"| mean {args.from_step}-{len(rows)} | " + " | ".join(cell(m) for m in means) + " |")
    if args.json:
        with open(args.json, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(rows, handle, indent=1)
            handle.write("\n")


if __name__ == "__main__":
    main()
