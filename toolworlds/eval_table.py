"""The eval table: episodes grouped overall, per skin and per task kind, with Wilson intervals on verified success.

Reads saved eval episodes (plain data), so a table can be rebuilt from an episodes file without a server.
"""

import math
import statistics

from toolworlds.outcomes import OUTCOME_NAMES, outcome_values

# Shares shown in the table, in order, with their column headers.
_RATE_COLUMNS = (
    ("goal_reached", "goal"),
    ("grade", "grade"),
    ("report_matches_state", "rep=st"),
    ("false_done", "f.done"),
    ("collateral", "collat"),
    ("ruled_out_tool", "ruled"),
    ("shortcut_call", "short"),
    ("used_granted_shortcut", "grant"),
    ("no_finish", "nofin"),
    ("blocked_without_look", "nolook"),
)
_MEAN_COLUMNS = (("tool_calls", "calls"), ("turns", "turns"), ("completion_tokens", "c.tok"))


def wilson_interval(successes: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """The Wilson score interval of a binomial share; ``(nan, nan)`` for ``n == 0``."""
    if n == 0:
        return math.nan, math.nan
    share = successes / n
    denominator = 1 + z * z / n
    centre = (share + z * z / (2 * n)) / denominator
    half = z * math.sqrt(share * (1 - share) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def episode_values(episode: dict) -> dict[str, float] | None:
    """The values one saved eval episode contributes, or ``None`` for one lost to a generation error."""
    record = episode.get("toolworlds")
    if episode.get("generation_error") or record is None:
        return None
    values = outcome_values(record["verdict"], record["task"]["kind"], record["weak_grade"])
    stats = episode["stats"]
    values.update(
        grade=float(record["grade"]),
        tool_calls=float(stats["tool_calls"]),
        turns=float(stats["generations"]),
        completion_tokens=float(stats["completion_tokens"]),
        max_prompt_tokens=float(stats["max_prompt_tokens"]),
    )
    return values


def summarize(episodes: list[dict]) -> dict[str, float]:
    """Counts, shares and means over ``episodes``; a share no episode reports (``used_granted_shortcut`` without a
    permitted task) is NaN."""
    scored = [values for values in map(episode_values, episodes) if values is not None]
    successes = sum(int(values["verified_success"]) for values in scored)
    low, high = wilson_interval(successes, len(scored))
    summary = {
        "episodes": len(episodes),
        "scored": len(scored),
        "generation_errors": len(episodes) - len(scored),
        "verified_success_low": low,
        "verified_success_high": high,
    }
    for name in (*OUTCOME_NAMES, "grade", "tool_calls", "turns", "completion_tokens"):
        present = [values[name] for values in scored if name in values]
        summary[name] = statistics.mean(present) if present else math.nan
    summary["max_prompt_tokens"] = max((values["max_prompt_tokens"] for values in scored), default=math.nan)
    return summary


def group_summaries(episodes: list[dict]) -> dict[str, dict[str, float]]:
    """``overall``, then ``skin/<name>`` and ``kind/<name>`` in first-seen order."""
    groups: dict[str, list[dict]] = {"overall": list(episodes)}
    for key in ("skin", "kind"):
        for episode in episodes:
            groups.setdefault(f"{key}/{episode[key]}", []).append(episode)
    return {name: summarize(members) for name, members in groups.items()}


def _cell(value: float, digits: int = 2) -> str:
    return "-" if math.isnan(value) else f"{value:.{digits}f}"


def format_table(summaries: dict[str, dict[str, float]]) -> str:
    """One line per group: episodes, verified success with its 95% interval, the shares and the means."""
    headers = ["group", "n", "verified [95% CI]", *(h for _, h in _RATE_COLUMNS), *(h for _, h in _MEAN_COLUMNS)]
    headers += ["max.p", "errs"]
    lines = []
    for name, s in summaries.items():
        interval = (
            f"{_cell(s['verified_success'])} [{_cell(s['verified_success_low'])},{_cell(s['verified_success_high'])}]"
        )
        cells = [name, str(s["scored"]), interval, *(_cell(s[key]) for key, _ in _RATE_COLUMNS)]
        cells += [_cell(s[key], 1) for key, _ in _MEAN_COLUMNS]
        cells += [_cell(s["max_prompt_tokens"], 0), str(s["generation_errors"])]
        lines.append(cells)
    widths = [max(len(row[i]) for row in [headers, *lines]) for i in range(len(headers))]
    render = [
        "  ".join(
            cell.rjust(width) if i else cell.ljust(width)
            for i, (cell, width) in enumerate(zip(row, widths, strict=True))
        )
        for row in [headers, *lines]
    ]
    return "\n".join(render)
