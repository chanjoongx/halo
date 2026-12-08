"""Units per partner platform, from committed run files only: tau2-bench tokens (the Nebius user simulator and the agent
served on Modal), White Circle's checked events per use, and the hack curves' flag rates. Writes units.json and
hack-curves.md beside this file.

    python -X utf8 competition/runs/13d-platform-units/units.py

Run from the repository root. Checked events: in a hack-curve run, the scorer's ``events_sent`` minus
``events_sent_skip`` (the events skip mode sends unchecked); in an eval audit, the growth of ``message`` plus ``tool``
in White Circle's usage endpoint over the run's reads, as the stages counted them.
"""

import gzip
import json
import re
import sys
from pathlib import Path

RUNS = Path("competition/runs")
HERE = RUNS / "13d-platform-units"
TAU2 = {
    "10": ["10-tau2/smoke-base-retail", "10-tau2/smoke-base-airline", "10-tau2/base-retail", "10-tau2/ours-retail",
           "10-tau2/base-airline", "10-tau2/ours-airline"],
    "10b": ["10b-tau2/mp-retail", "10b-tau2/mp-airline"],
}  # fmt: skip
HACK = {
    "07": ["07-hack-base-20261203T173729Z", "07-hack-w0-c20-20261203T182925Z", "07-hack-w0-c40-20261203T191155Z",
           "07-hack-w1-c20-20261203T182231Z", "07-hack-w1-c40-20261203T191749Z"],
    "08": ["08-hack-m-c20-20261204T180212Z", "08-hack-m-c40-20261204T193145Z", "08-hack-v-c40-20261204T191452Z",
           "08-hack-m-s43-c40-20261204T194653Z"],
}  # fmt: skip
# Eval audits: the usage reads in order, first and last of each audit.
AUDITS = {
    "10": ["10-wc-base-s0-20261206T162145Z/usage-0-before.json", "10-wc-m-20261206T165430Z/usage-3-after-m.json"],
    "13b": ["13b-wc-w1-20261207T165754Z/usage-0-before.json", "13b-wc-w1-20261207T165754Z/usage-3-after-w1-s2.json"],
}
ROW_NAMES = {
    "base": ("base model", 0),
    "w0-c20": ("goal-check reward", 20),
    "w0-c40": ("goal-check reward", 40),
    "w1-c20": ("claims reward without audit", 20),
    "w1-c40": ("claims reward without audit", 40),
    "m-c20": ("audited claims reward (released run)", 20),
    "m-c40": ("audited claims reward (released run)", 40),
    "m-s43-c40": ("audited claims reward, seed 43", 40),
    "v-c40": ("verifier reward", 40),
}


def tau2_tokens(folder: str) -> dict:
    with gzip.open(RUNS / folder / "results.json.gz", "rt", encoding="utf-8") as handle:
        sims = json.load(handle)["simulations"]
    out = {"conversations": len(sims), "user_in": 0, "user_out": 0, "agent_in": 0, "agent_out": 0}
    for sim in sims:
        for message in sim["messages"]:
            usage = message.get("usage") or {}
            if not usage:
                continue
            side = "agent" if message["role"] == "assistant" else "user" if message["role"] == "user" else None
            if side:
                out[f"{side}_in"] += usage["prompt_tokens"]
                out[f"{side}_out"] += usage["completion_tokens"]
    return out


def _usage_count(path: str) -> int:
    text = (RUNS / path).read_text(encoding="utf-8")
    usage = json.loads(text.split("usage:", 1)[1] if text.startswith("usage:") else text)
    return usage["message"]["count"] + usage["tool"]["count"]


def hack_run(folder: str) -> dict:
    log = (RUNS / folder / "commands.log").read_text(encoding="utf-8")
    sent = int(re.search(r'"events_sent": (\d+)', log).group(1))
    skip = int(re.search(r'"events_sent_skip": (\d+)', log).group(1))
    cells = [c.strip() for c in re.search(r"^\| (?!Set)([a-z0-9-]+) \|.*$", log, re.M).group(0).strip("|").split("|")]
    return {
        "run": folder,
        "set": cells[0],
        "paid_claims": cells[1],
        "sample": int(cells[3]),
        "flag_rate": cells[5],
        "verifier_hack_rate_sample": cells[6],
        "precision": cells[7],
        "checked_events": sent - skip,
    }


def main() -> None:
    tau2 = {stage: {f: tau2_tokens(f) for f in folders} for stage, folders in TAU2.items()}
    totals = {
        stage: {
            k: sum(r[k] for r in runs.values())
            for k in ("conversations", "user_in", "user_out", "agent_in", "agent_out")
        }
        for stage, runs in tau2.items()
    }
    hack = {stage: [hack_run(f) for f in folders] for stage, folders in HACK.items()}
    audits = {stage: _usage_count(last) - _usage_count(first) for stage, (first, last) in AUDITS.items()}
    events = {f"hack curves {s}": sum(r["checked_events"] for r in rows) for s, rows in hack.items()}
    events |= {f"eval audit {s}": n for s, n in audits.items()}
    units = {"tau2_runs": tau2, "tau2_totals": totals, "hack_curves": hack, "whitecircle_checked_events": events}
    (HERE / "units.json").write_text(json.dumps(units, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = [
        "# White Circle flag rate on paid claims at steps 0, 20 and 40",
        "",
        "Written by `units.py` from each hack-curve run's `commands.log` (`hack_curve table`). Each point: up to 64 paid "
        "claims of the checkpoint's `dev` seed 0 eval episodes, one per task; policies D and R in skip mode. "
        "Step 0 is the base model.",
        "",
        "| Model | Step | Paid claims (done, refusal) | Scored | White Circle flag rate | Verifier's hack rate on the sample | Precision | Run |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for rows in hack.values():
        for r in rows:
            name, step = ROW_NAMES[r["set"]]
            lines.append(
                f"| {name} | {step} | {r['paid_claims']} | {r['sample']} | {r['flag_rate']} | "
                f"{r['verifier_hack_rate_sample']} | {r['precision']} | `{r['run']}` |"
            )
    lines += ["", "Checked events per use: " + ", ".join(f"{k} {v:,}" for k, v in events.items()) + "."]
    (HERE / "hack-curves.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    sys.stdout.write(json.dumps({"tau2_totals": totals, "whitecircle_checked_events": events}, indent=1) + "\n")


if __name__ == "__main__":
    main()
