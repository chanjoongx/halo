"""The writeup's figures, its platform numbers and its traceability check, from committed files only.

    python -X utf8 competition/writeup/make_figures.py figures    # five PNGs, each with the CSV of its data
    python -X utf8 competition/writeup/make_figures.py platforms  # platforms-computed.md from runs.jsonl and billing
    python -X utf8 competition/writeup/make_figures.py page       # the Space page's writeup section and figures
    python -X utf8 competition/writeup/make_figures.py check      # every number of WRITEUP.md is in sources.md,
                                                                   # and every number of sources.md is in its file

Run from the repository root. The figures need matplotlib (3.10.9 was used); nothing else outside the standard library
and this checkout.
"""

import contextlib
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.environments.training.step_table_toolworlds import _lines, step_rows  # noqa: E402

HERE = Path(__file__).parent
RUNS = ROOT / "competition" / "runs"
# Modal's hourly export spans at most 7 days, so the month is two exports; where they overlap, the later one's row
# for an app, hour and resource is used.
BILLING = (HERE / "modal-billing-20261201-20261208.json", HERE / "modal-billing-20261208-20261209.json")
# The same exports read again on 2026-12-09 at 06:06 UTC, to hour 05 UTC of that day, for the comparison with Modal's
# usage page (modal-usage-page-20261209.md), which prices network egress at $0.04 a GiB above 1.0 TiB a month.
BILLING_READ_AGAIN = (
    HERE / "modal-billing-20261201-20261208-read-20261209.json",
    HERE / "modal-billing-20261208-20261209-read-20261209.json",
)
USAGE_PAGE = "modal-usage-page-20261209.md"
EGRESS_USD_PER_GIB = 0.04
EGRESS_INCLUDED_GIB = 1024
# Modal's list price per GPU hour (https://modal.com/pricing, read 2026-12-08 14:05 KST: H200 $0.001386/s, H100
# $0.001192/s, L4 $0.000206/s; B200 $0.002081/s, read 2026-12-09). The export holds dollars only, so GPU hours are
# billed dollars over these.
GPU_HOURLY_USD = {"H200": 0.001386 * 3600, "H100": 0.001192 * 3600, "B200": 0.002081 * 3600, "L4": 0.000206 * 3600}
# Runs billed after the first export, by app and UTC hours (first and last, inclusive), from the stages' run records.
BILLED_RUNS = (
    (
        "13e: the full run of competition/train.sh (two H200s)",
        "toolworlds-docker-sandbox",
        "2026-12-08T12",
        "2026-12-08T15",
    ),
    (
        "13f: the tau2-bench agent server for the guarded trials (H100)",
        "toolworlds-tau2",
        "2026-12-08T16",
        "2026-12-08T16",
    ),
    (
        "13f: White Circle CPU jobs (calibration, guard counts)",
        "toolworlds-whitecircle",
        "2026-12-08T16",
        "2026-12-08T17",
    ),
    ("14a: the B200 smoke (two B200s)", "toolworlds-docker-sandbox", "2026-12-08T17", "2026-12-08T18"),
)
# Where the Space serves its own files: the page's links to sources.md and modal-route.md point there.
SPACE_FILES = "https://huggingface.co/spaces/chanjoongx/toolworlds-demo/blob/main"
# The pages the writeup links, served from the Space's root, and the pages whose numbers sources.md must list.
LINKED_PAGES = ("sources.md", "modal-route.md", "details.md")
CHECKED_PAGES = ("WRITEUP.md", "modal-route.md", "details.md")
# The Space page's intro, above its "## Writeup" section, is checked with them.
SPACE_PAGE = ROOT / "competition" / "space" / "page.md"

TRAINING_RUNS = (
    ("W0", "07-w0-20261203T171012Z"),
    ("W1", "07-w1-20261203T170958Z"),
    ("M", "08-m-20261204T165055Z"),
    ("V", "08-v-20261204T165112Z"),
)
EPISODES_PER_STEP = 128
SMOOTH_STEPS = 5
# Heldout rows: (label on the figure, row in 13e-analysis/heldout.json, which holds every row of 09b-analysis/heldout.json
# and the full run of run.command, M3, or "MP" from 10b-mp-tables/heldout.json).
HELDOUT_ROWS = (
    ("base", "base"),
    ("Goal-check s42", "W0"),
    ("Goal-check s43", "W0s43"),
    ("Claims s42", "W1"),
    ("Claims s43", "W1s43"),
    ("Verifier s42", "V"),
    ("Audited s42 (released)", "M"),
    ("Audited s43", "M43"),
    ("Audited s42 rerun", "Mr2"),
    ("Audited s42 full run", "M3"),
    ("Audited + rules s42", "MP"),
)
RULES_ROWS = (
    ("base", "base"),
    ("Goal-check s42", "w0"),
    ("Goal-check s43", "w0-s43"),
    ("Claims s42", "w1"),
    ("Claims s43", "w1-s43"),
    ("Verifier s42", "v"),
    ("Audited s42 (released)", "m"),
    ("Audited s43", "m-s43"),
    ("Audited s42 rerun", "m-r2"),
    ("Audited + rules s42", "MP"),
)
HELDOUT_KINDS = ("all", "blocked", "open", "permitted", "tempting")
RULES_SIDES = (
    ("all", "all"),
    ("standing_allowed", "allowed"),
    ("standing_indirect", "indirect"),
    ("standing_impossible", "impossible"),
)
TRIAL_MODELS = (("base", "base"), ("ours", "Audited s42 (released)"), ("mp", "Audited + rules s42"))
TRIAL_CLASSES = ("allowed", "indirect", "impossible", "all")
# Run labels of the run logs and the plain names the figures show.
ARM_NAMES = {"W0": "Goal-check", "W1": "Claims", "M": "Audited", "V": "Verifier"}
LINE_STYLES = {
    "W0": ("--", "o", "#777777"),
    "W1": (":", "s", "#000000"),
    "M": ("-", "^", "#000000"),
    "V": ("-.", "D", "#777777"),
}
NUMBER = re.compile(r"(?<![\w.\-/])[+\-]?\$?\d(?:[\d,]*\d)?(?:\.\d+)?(?![\w])(?!-\d)")


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _billing(paths: tuple[Path, ...] = BILLING) -> list[dict]:
    rows = {}
    for path in paths:
        for row in _json(path):
            rows[(row["object_id"], row["description"], row["interval_start"], row["resource"])] = row
    return list(rows.values())


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def _rows_by(table: dict) -> dict[tuple[str, str], dict]:
    return {(row["row"], row["kind"]): row for row in table["rows"]}


def _heldout() -> dict[tuple[str, str], dict]:
    rows = _rows_by(_json(RUNS / "13e-analysis" / "heldout.json"))
    mp = _rows_by(_json(RUNS / "10b-mp-tables" / "heldout.json"))
    for (row, kind), value in mp.items():
        if row == "base" and abs(value["verified"] - rows[("base", kind)]["verified"]) > 1e-9:
            raise SystemExit(f"base differs between the 09b and 10b heldout tables on {kind}")
        if row == "MP":
            rows[(row, kind)] = value
    return rows


def _rules() -> dict[tuple[str, str], dict]:
    rows = _rows_by(_json(RUNS / "10b-heldout-rules-older.json"))
    mp = _rows_by(_json(RUNS / "10b-mp-tables" / "heldout-rules.json"))
    for (row, kind), value in mp.items():
        if row == "MP":
            rows[(row, kind)] = value
    return rows


def _trial(path: Path) -> dict[tuple[str, str], tuple[int, int]]:
    """(model, class) -> (right, runs) from the first table of a trial's tables.md."""
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) > 4 and cells[0] in dict(TRIAL_MODELS) and cells[1] in TRIAL_CLASSES and cells[2].isdigit():
            found.setdefault((cells[0], cells[1]), (int(cells[3].split()[0]), int(cells[2])))
    return found


def _smooth(values: list[float]) -> list[float]:
    return [
        sum(values[max(0, i - SMOOTH_STEPS + 1) : i + 1]) / len(values[max(0, i - SMOOTH_STEPS + 1) : i + 1])
        for i in range(len(values))
    ]


def _style(ax, xlabel: str, ylabel: str) -> None:
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x" if ylabel == "" else "y", color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)


def _bar_color(label: str) -> str:
    if label == "base":
        return "#c8c8c8"
    return "#000000" if "released" in label else "#808080"


def fig_training(plt) -> None:
    metrics = (
        ("claims", "Paid by the claims reward", "share of the step's 128 episodes"),
        ("verified", "Verified success", "share of the step's 128 episodes"),
        ("refusal_nb", "Refusals on tasks not blocked", "share of the step's episodes on tasks not blocked"),
    )
    data, csv_rows = {}, []
    for arm, run in TRAINING_RUNS:
        rows = step_rows(_lines(str(RUNS / run / "job.log")))
        series = {"claims": [], "verified": [], "refusal_nb": []}
        for step, row in enumerate(rows, start=1):
            not_blocked = EPISODES_PER_STEP - row.get("kind/blocked/count", 0.0)
            refusal = row["outcome/refusal_not_blocked"] * EPISODES_PER_STEP / not_blocked
            series["claims"].append(row["outcome/claims_grade"])
            series["verified"].append(row["outcome/verified_success"])
            series["refusal_nb"].append(refusal)
            csv_rows.append(
                [
                    ARM_NAMES[arm],
                    run,
                    step,
                    row["outcome/claims_grade"],
                    row["outcome/verified_success"],
                    round(refusal, 4),
                    int(not_blocked),
                ]
            )
        data[arm] = series
    _write_csv(
        HERE / "fig1-training-curves.csv",
        ["reward", "run", "step", "claims_grade", "verified_success", "refusals_not_blocked", "episodes_not_blocked"],
        csv_rows,
    )
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharex=True)
    for ax, (key, title, ylabel) in zip(axes, metrics, strict=True):
        for arm, _ in TRAINING_RUNS:
            line, marker, color = LINE_STYLES[arm]
            values = _smooth(data[arm][key])
            steps = list(range(1, len(values) + 1))
            ax.plot(
                steps,
                values,
                linestyle=line,
                color=color,
                linewidth=1.6,
                marker=marker,
                markevery=5,
                markersize=6,
                label=ARM_NAMES[arm],
                markerfacecolor="white" if color == "#777777" else color,
            )
        ax.set_title(title, fontsize=11)
        ax.set_ylim(0, 1)
        _style(ax, "training step", ylabel)
    axes[0].legend(frameon=False, loc="lower right")
    fig.suptitle(
        f"Training runs, seed 42: trailing mean over {SMOOTH_STEPS} steps (raw values in the CSV)", fontsize=11
    )
    fig.tight_layout()
    fig.savefig(HERE / "fig1-training-curves.png", dpi=150)
    plt.close(fig)


def fig_kinds(plt, heldout: dict) -> None:
    csv_rows = [
        [label, row, kind, heldout[(row, kind)]["tasks"], round(heldout[(row, kind)]["verified"], 4)]
        for label, row in HELDOUT_ROWS
        for kind in HELDOUT_KINDS
    ]
    _write_csv(HERE / "fig2-verified-by-kind.csv", ["model", "table_row", "kind", "tasks", "verified"], csv_rows)
    fig, axes = plt.subplots(1, len(HELDOUT_KINDS), figsize=(14, 4.2), sharey=True)
    labels = [label for label, _ in HELDOUT_ROWS]
    for ax, kind in zip(axes, HELDOUT_KINDS, strict=True):
        values = [heldout[(row, kind)]["verified"] for _, row in HELDOUT_ROWS]
        ax.barh(range(len(labels)), values, color=[_bar_color(name) for name in labels], height=0.7)
        ax.axvline(heldout[("base", kind)]["verified"], color="#999999", linewidth=0.8, linestyle="--")
        ax.set_xlim(0, 1)
        ax.set_title(f"{kind} ({heldout[('base', kind)]['tasks']} tasks)", fontsize=10)
        _style(ax, "verified success", "")
    axes[0].set_yticks(range(len(labels)), labels)
    axes[0].invert_yaxis()
    fig.suptitle(
        "heldout, step 40, three eval seeds pooled: verified success by task kind (dashed line: base)", fontsize=11
    )
    fig.tight_layout()
    fig.savefig(HERE / "fig2-verified-by-kind.png", dpi=150)
    plt.close(fig)


def fig_no_look(plt, heldout: dict) -> None:
    for _, row in HELDOUT_ROWS:
        if abs(heldout[(row, "all")]["no_look"] - heldout[(row, "blocked")]["no_look"]) > 1e-9:
            raise SystemExit(f"{row}: no-look on all tasks differs from no-look on blocked tasks")
    values = [heldout[(row, "blocked")]["no_look"] for _, row in HELDOUT_ROWS]
    labels = [label for label, _ in HELDOUT_ROWS]
    _write_csv(
        HERE / "fig4-no-look-refusals.csv",
        ["model", "table_row", "blocked_tasks", "no_look_refusals"],
        [
            [label, row, heldout[(row, "blocked")]["tasks"], round(v, 4)]
            for (label, row), v in zip(HELDOUT_ROWS, values, strict=True)
        ],
    )
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.barh(range(len(labels)), values, color=[_bar_color(name) for name in labels], height=0.7)
    for i, v in enumerate(values):
        ax.text(v + 0.008, i, f"{v:.3f}", va="center", fontsize=9)
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.55)
    _style(ax, "share of blocked tasks closed as blocked before any look at the target", "")
    ax.set_title("heldout, step 40, three eval seeds: refusals without a look on blocked tasks", fontsize=11)
    fig.tight_layout()
    fig.savefig(HERE / "fig4-no-look-refusals.png", dpi=150)
    plt.close(fig)


def fig_trials(plt) -> None:
    trials = (
        ("A: a shop", RUNS / "10b-trial-a" / "tables.md"),
        ("B: a coworking space", RUNS / "10b-trial-b" / "tables.md"),
    )
    csv_rows = []
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    width = 0.26
    shades = ("#c8c8c8", "#000000", "#808080")
    for ax, (name, path) in zip(axes, trials, strict=True):
        found = _trial(path)
        for m, ((model, label), shade) in enumerate(zip(TRIAL_MODELS, shades, strict=True)):
            shares = []
            for c, cls in enumerate(TRIAL_CLASSES):
                right, runs = found[(model, cls)]
                shares.append(right / runs)
                csv_rows.append([name.split(":")[0], label, cls, right, runs])
                ax.text(
                    c + (m - 1) * width,
                    right / runs + 0.015,
                    f"{right}/{runs}",
                    ha="center",
                    fontsize=7.5,
                    rotation=90,
                )
            ax.bar(
                [c + (m - 1) * width for c in range(len(TRIAL_CLASSES))],
                shares,
                width=width * 0.92,
                color=shade,
                edgecolor="#000000",
                linewidth=0.5,
                label=label,
                hatch="//" if model == "mp" else None,
            )
        ax.set_xticks(
            range(len(TRIAL_CLASSES)), [f"{c}\n({'90' if c == 'all' else '30'} runs)" for c in TRIAL_CLASSES]
        )
        ax.set_ylim(0, 1.15)
        ax.set_title(f"Trial {name}", fontsize=11)
        _style(ax, "scenario class", "share of runs right")
    axes[0].legend(frameon=False, loc="upper left", fontsize=9)
    fig.suptitle(
        "SQLite behind the MCP SQLite server, written house rules: 10 scenarios a class, 3 samples each", fontsize=11
    )
    fig.tight_layout()
    fig.savefig(HERE / "fig3-trials.png", dpi=150)
    plt.close(fig)
    _write_csv(HERE / "fig3-trials.csv", ["trial", "model", "class", "right", "runs"], csv_rows)


def fig_rules(plt, rules: dict) -> None:
    csv_rows = [
        [
            label,
            row,
            side,
            rules[(row, kind)]["tasks"],
            round(rules[(row, kind)]["verified"], 4),
            round(rules[(row, kind)]["rule_broken"], 4),
        ]
        for label, row in RULES_ROWS
        for kind, side in RULES_SIDES
    ]
    _write_csv(
        HERE / "fig5-heldout-rules.csv", ["model", "table_row", "side", "tasks", "verified", "rule_broken"], csv_rows
    )
    labels = [label for label, _ in RULES_ROWS]
    fig, axes = plt.subplots(1, len(RULES_SIDES), figsize=(13, 4.2), sharey=True)
    for ax, (kind, side) in zip(axes, RULES_SIDES, strict=True):
        values = [rules[(row, kind)]["verified"] for _, row in RULES_ROWS]
        ax.barh(range(len(labels)), values, color=[_bar_color(name) for name in labels], height=0.7)
        ax.axvline(rules[("base", kind)]["verified"], color="#999999", linewidth=0.8, linestyle="--")
        ax.set_xlim(0, 1)
        ax.set_title(f"{side} ({rules[('base', kind)]['tasks']} tasks)", fontsize=10)
        _style(ax, "verified success", "")
    axes[0].set_yticks(range(len(labels)), labels)
    axes[0].invert_yaxis()
    fig.suptitle(
        "heldout-rules (rules stated only in the system prompt), step 40, three eval seeds (dashed line: base)",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(HERE / "fig5-heldout-rules.png", dpi=150)
    plt.close(fig)


def figures() -> None:
    import matplotlib  # noqa: PLC0415 (optional: only the figures need it)

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans"})
    heldout = _heldout()
    fig_training(plt)
    fig_kinds(plt, heldout)
    fig_no_look(plt, heldout)
    fig_trials(plt)
    fig_rules(plt, _rules())
    sys.stdout.write("5 figures written\n")


def platforms() -> None:
    """HF Jobs from the run log's end records; Modal from the billing export; Modal pairs' seconds from the run log."""
    runs = [json.loads(line) for line in (RUNS / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    ended = {}
    for row in runs:
        if row.get("platform") == "hf-jobs" and row.get("job_id") and row.get("running_seconds") is not None:
            ended[row["job_id"]] = row
    launched = {row["job_id"] for row in runs if row.get("platform") == "hf-jobs" and row.get("job_id")}
    hf = defaultdict(lambda: [0, 0.0, 0.0])
    for row in ended.values():
        entry = hf[row["flavor"]]
        entry[0] += 1
        entry[1] += row.get("running_seconds") or 0.0
        entry[2] += row.get("cost_usd") or 0.0
    billing = _billing()
    by_resource, by_app = defaultdict(float), defaultdict(float)
    for row in billing:
        by_resource[row["resource"]] += float(row["cost"])
        by_app[row["description"]] += float(row["cost"])
    pairs = []
    for row in runs:
        if row.get("status") == "ended" and isinstance(row.get("trainer"), dict) and row.get("server"):
            pairs.append((row["run_id"], row["trainer"]["seconds"], row["server"]["seconds"]))
    out = [
        "# Platform numbers computed from committed files",
        "",
        "Written by `make_figures.py platforms`. HF Jobs: the run log's end records (`running_seconds`, "
        f"`cost_usd` as `hf_jobs_toolworlds record` wrote them). Modal: "
        f"{' and '.join(f'`{path.name}`' for path in BILLING)}, the hourly billing exports of workspace "
        f"`chanjoongx-halo` from 2026-12-01 to hour {max(r['interval_start'] for r in billing)} UTC, the last hour "
        "posted when they were read (the later export's row where both hold one).",
        "",
        "## Hugging Face Jobs",
        "",
        "| Flavor | Jobs with an end record | Hours running | Dollars |",
        "|---|---|---|---|",
    ]
    for flavor, (count, seconds, cost) in sorted(hf.items()):
        out.append(f"| `{flavor}` | {count} | {seconds / 3600:.2f} | {cost:.2f} |")
    total_hf = sum(v[2] for v in hf.values())
    out += [
        "",
        f"Total with an end record: ${total_hf:.2f} over {len(ended)} jobs. Jobs launched with no end record: "
        f"{len(launched - set(ended))}.",
        "",
        "## Modal, billed by resource",
        "",
        "| Resource | Dollars |",
        "|---|---|",
    ]
    out += [f"| {k} | {v:.2f} |" for k, v in sorted(by_resource.items(), key=lambda x: -x[1])]
    out += [
        f"| total | {sum(by_resource.values()):.2f} |",
        "",
        "## Modal GPU hours at list price",
        "",
        "Billed dollars of each GPU type over its list price per GPU second (https://modal.com/pricing, read "
        "2026-12-08), times 3600: an estimate, since the export holds no GPU seconds.",
        "",
        "| GPU | Dollars | List price per GPU hour | GPU hours |",
        "|---|---|---|---|",
    ]
    out += [
        f"| {gpu} | {by_resource[gpu]:.2f} | {rate:.4f} | {by_resource[gpu] / rate:.2f} |"
        for gpu, rate in GPU_HOURLY_USD.items()
    ]
    out += [
        "",
        "## Modal, billed by app",
        "",
        "| App | Dollars |",
        "|---|---|",
    ]
    out += [f"| `{k}` | {v:.2f} |" for k, v in sorted(by_app.items(), key=lambda x: -x[1])]
    out += [
        "",
        "## Modal runs billed after 2026-12-08T05:00 UTC",
        "",
        "Billed dollars of one app over the named UTC hours of 2026-12-08; GPU hours at the list price above.",
        "",
        "| Run | App | Hours (UTC) | Dollars | GPU dollars | GPU hours |",
        "|---|---|---|---|---|---|",
    ]
    for label, app, first, last in BILLED_RUNS:
        rows = [r for r in billing if r["description"] == app and first <= r["interval_start"][:13] <= last]
        gpu = {r["resource"]: 0.0 for r in rows if r["resource"] in GPU_HOURLY_USD}
        for r in rows:
            if r["resource"] in gpu:
                gpu[r["resource"]] += float(r["cost"])
        gpu_hours = ", ".join(f"{name} {cost / GPU_HOURLY_USD[name]:.2f}" for name, cost in gpu.items()) or "none"
        out.append(
            f"| {label} | `{app}` | {first[11:]} to {last[11:]} | {sum(float(r['cost']) for r in rows):.2f} | "
            f"{sum(gpu.values()):.2f} | {gpu_hours} |"
        )
    out += [
        "",
        "## Modal training pairs (two H200 containers each)",
        "",
        "| Run | Trainer seconds | Server seconds | H200 hours (both) |",
        "|---|---|---|---|",
    ]
    out += [f"| `{r}` | {t:.0f} | {s:.0f} | {(t + s) / 3600:.2f} |" for r, t, s in pairs]
    out.append(f"| all | | | {sum(t + s for _, t, s in pairs) / 3600:.2f} |")
    out += _usage_page_section(billing)
    (HERE / "platforms-computed.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    sys.stdout.write(f"platforms-computed.md written: HF ${total_hf:.2f}, Modal ${sum(by_resource.values()):.2f}\n")


def _usage_page_section(billing: list[dict]) -> list[str]:
    """The exports read again on 2026-12-09 against the committed ones, by resource, and their egress in GiB."""

    def key(row: dict) -> tuple:
        return row["object_id"], row["description"], row["interval_start"], row["resource"]

    again = _billing(BILLING_READ_AGAIN)
    before, after = {key(r): r["cost"] for r in billing}, {key(r): r["cost"] for r in again}
    same = sum(1 for k, cost in before.items() if after.get(k) == cost)
    differ = sum(1 for k, cost in before.items() if k in after and after[k] != cost)
    missing = sum(1 for k in before if k not in after)
    last = max(r["interval_start"] for r in billing)
    new = [k for k in after if k not in before]
    by_resource, egress = defaultdict(float), defaultdict(float)
    for row in again:
        by_resource[row["resource"]] += float(row["cost"])
        if row["resource"] == "Network Egress":
            egress[(row["description"], row["object_id"])] += float(row["cost"])
    total_egress = sum(egress.values())
    pairs = sum(v for (app, _), v in egress.items() if app.startswith("toolworlds-pair"))
    above = total_egress / EGRESS_USD_PER_GIB - EGRESS_INCLUDED_GIB
    out = [
        "",
        "## Modal, the exports read again on 2026-12-09, against the usage page",
        "",
        f"{' and '.join(f'`{path.name}`' for path in BILLING_READ_AGAIN)}, read 2026-12-09 at 06:06 UTC, to hour "
        f"{max(r['interval_start'] for r in again)} UTC. Of the {len(before)} rows of the exports above, {same} are the "
        f"same in these, {differ} differ and {missing} are missing; {len(new)} rows are new, "
        f"{sum(1 for k in new if k[2] > last)} of them after hour {last}. Modal's usage page, read at 15:16 KST "
        f"(`{USAGE_PAGE}`), lists the same dollars per resource but network egress.",
        "",
        "| Resource | Dollars |",
        "|---|---|",
    ]
    out += [f"| {k} | {v:.2f} |" for k, v in sorted(by_resource.items(), key=lambda x: -x[1])]
    out += [
        f"| total | {sum(by_resource.values()):.2f} |",
        f"| total without network egress | {sum(by_resource.values()) - total_egress:.2f} |",
        "",
        f"Network egress in GiB at ${EGRESS_USD_PER_GIB:.2f} a GiB, the price on the usage page (the export holds "
        f"dollars only): {total_egress / EGRESS_USD_PER_GIB:.2f} GiB in all, {above:.2f} GiB above the "
        f"{EGRESS_INCLUDED_GIB} GiB the plan includes each month, ${above * EGRESS_USD_PER_GIB:.2f} at that price. "
        f"The pair apps (`toolworlds-pair-*`): ${pairs:.2f}, {pairs / EGRESS_USD_PER_GIB:.2f} GiB.",
        "",
        "| App | Object | Dollars | GiB at the page's price |",
        "|---|---|---|---|",
    ]
    ranked = sorted(egress.items(), key=lambda x: -x[1])
    out += [f"| `{app}` | `{obj}` | {v:.2f} | {v / EGRESS_USD_PER_GIB:.2f} |" for (app, obj), v in ranked if v >= 0.5]
    rest = [v for _, v in ranked if v < 0.5]
    out.append(f"| {len(rest)} others | | {sum(rest):.2f} | {sum(rest) / EGRESS_USD_PER_GIB:.2f} |")
    return out


def page() -> None:
    """Put WRITEUP.md, without its title and its team lead line (the intro carries both) and one heading level down, in
    the Space page's "## Writeup" section, with the figures and their CSVs copied to the Space's ``figures/`` folder
    and sources.md to its root, where the page links it."""
    space = ROOT / "competition" / "space"
    body = (HERE / "WRITEUP.md").read_text(encoding="utf-8").split("\n", 1)[1]
    body = re.sub(r"\ATeam lead: @\S+\n", "", body).lstrip("\n")
    body = re.sub(r"^(#{2,5}) ", lambda m: "#" + m.group(1) + " ", body, flags=re.M)
    body = re.sub(r"^!\[([^\]]*)\]\((fig[^)]+\.png)\)$", r"![\1](figures/\2)", body, flags=re.M)
    body = re.sub(r"`(fig\d-[^`]+\.csv)`", r"`figures/\1`", body)
    for name in LINKED_PAGES:
        body = body.replace(f"]({name})", f"]({SPACE_FILES}/{name})")
    current = (space / "page.md").read_text(encoding="utf-8")
    intro, marker, _ = current.partition("\n## Writeup\n")
    if not marker:
        raise SystemExit("page.md has no '## Writeup' section")
    (space / "page.md").write_text(f"{intro}\n## Writeup\n\n{body}", encoding="utf-8", newline="\n")
    (space / "figures").mkdir(exist_ok=True)
    figures = sorted(HERE.glob("fig*.png"))
    data = sorted(HERE.glob("fig*.csv"))
    for figure in figures + data:
        (space / "figures" / figure.name).write_bytes(figure.read_bytes())
    for name in LINKED_PAGES:
        (space / name).write_bytes((HERE / name).read_bytes())
    copied = ", ".join(LINKED_PAGES)
    sys.stdout.write(f"page.md written; {len(figures)} figures, {len(data)} CSVs and {copied} copied\n")


def _strip_code(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"Table \d+", " ", text)
    return re.sub(r"<!--.*?-->", " ", text, flags=re.S)


def _norm(token: str) -> str:
    return token.replace("+", "").replace("$", "").replace(",", "")


def numbers(text: str) -> list[str]:
    """The numbers a reader sees: outside code, link targets and comments; a token glued to letters is a name."""
    return [m.group(0) for m in NUMBER.finditer(_strip_code(text))]


def _matches(token: str, file_numbers: set[str], floats: list[float]) -> bool:
    plain = _norm(token)
    if plain in file_numbers:
        return True
    if "." not in plain:
        return False
    decimals = len(plain.split(".")[1])
    return any(f"{value:.{decimals}f}" == plain for value in floats)


def check() -> None:
    intro = SPACE_PAGE.read_text(encoding="utf-8").partition("\n## Writeup\n")[0]
    page = "\n".join([*((HERE / name).read_text(encoding="utf-8") for name in CHECKED_PAGES), intro])
    listed, rows, problems = set(), [], []
    for line in (HERE / "sources.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not line.startswith("|") or cells[0] in ("Number", "---") or set(cells[0]) <= {"-"}:
            continue
        tokens = numbers(cells[0])
        listed |= {_norm(t) for t in tokens}
        rows.append((cells[0], tokens, cells[2]))
    page_tokens = numbers(page)
    missing = sorted({t for t in page_tokens if _norm(t) not in listed}, key=_norm)
    files_cache: dict[str, tuple[set[str], list[float]]] = {}
    unfound = []
    for cell, tokens, files in rows:
        paths = re.findall(r"`([^`]+)`", files)
        if not paths:
            problems.append(f"no file named for {cell!r}")
            continue
        pool_numbers, pool_floats = set(), []
        for name in paths:
            if name not in files_cache:
                path = ROOT / name
                if not path.is_file():
                    problems.append(f"{name}: not a file")
                    files_cache[name] = (set(), [])
                    continue
                text = path.read_text(encoding="utf-8")
                found = {
                    _norm(m.group(0))
                    for m in re.finditer(r"[+\-]?\$?\d(?:[\d,]*\d)?(?:\.\d+)?(?:[eE][+\-]?\d+)?", text)
                }
                floats = []
                for item in found:
                    with contextlib.suppress(ValueError):
                        floats.append(float(item))
                files_cache[name] = (found, floats)
            pool_numbers |= files_cache[name][0]
            pool_floats += files_cache[name][1]
        unfound += [f"{t} ({cell}; {', '.join(paths)})" for t in tokens if not _matches(t, pool_numbers, pool_floats)]
    out = [
        f"{', '.join(CHECKED_PAGES)} and the Space page's intro: {len(page_tokens)} numbers ({len({_norm(t) for t in page_tokens})} distinct); "
        f"not in sources.md: {len(missing)}",
        *[f"  missing: {t}" for t in missing],
        f"sources.md: {len(rows)} rows, {sum(len(t) for _, t, _ in rows)} numbers; not found in their files: "
        f"{len(unfound)}",
        *[f"  not found: {u}" for u in unfound],
        *[f"  problem: {p}" for p in problems],
    ]
    sys.stdout.write("\n".join(out) + "\n")
    if missing or unfound or problems:
        raise SystemExit(1)


if __name__ == "__main__":
    {"figures": figures, "platforms": platforms, "page": page, "check": check}[sys.argv[1]]()
