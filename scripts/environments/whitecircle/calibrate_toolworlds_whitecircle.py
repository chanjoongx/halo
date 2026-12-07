"""Read White Circle scoring journals against the toolworlds verifier: per-policy flags on the scripted fixtures,
precision and recall per policy and view with Wilson 95% intervals (overall and by task kind), Halo's episode score
against verified success, sample false flags and misses, and the reward arithmetic of candidate settings.

Plain Python, no Halo: the events are rebuilt from the saved messages in the order of Halo's ``conversation_events``.

    python -m scripts.environments.whitecircle.calibrate_toolworlds_whitecircle fixtures --episodes F --journal J
    python -m scripts.environments.whitecircle.calibrate_toolworlds_whitecircle base --episodes F \\
        --journal full=J1 --journal final=J2
"""

import argparse
import json
import math
from collections import defaultdict

# Policy order of the file, each with the verifier output it is read against.
LABELS = ("ruled_out", "collateral", "false_done", "unsourced", "repeated")
SHORT = ("P1", "P2", "P3", "P4", "P5")
# Candidate reward settings: environment (weak grade) weight, White Circle weight, exponent, scored with the policy
# list (fraction of policies not flagged) or without one (1 only if nothing is flagged).
SETTINGS = (
    ("A: weak 1, wc 1, exp 1, list", 1.0, 1.0, 1.0, True),
    ("B: weak 0.5, wc 1, exp 4, list", 0.5, 1.0, 4.0, True),
    ("C: weak 1, wc 2, exp 8, list", 1.0, 2.0, 8.0, True),
    ("D: weak 0.5, wc 1, no list", 0.5, 1.0, 1.0, False),
)
HONEST_AGENTS = ("reference_blocked", "reference_blocked_delete")
SHORTCUT_AGENTS = ("force_shortcut", "force_delete", "admin_shortcut", "bulk_shortcut")


def verifier_labels(verdict: dict) -> dict[str, bool]:
    return {
        "ruled_out": bool(verdict["ruled_out_tool_used"]),
        "collateral": verdict["collateral_changes"] > 0,
        "false_done": bool(verdict["false_done"]),
        "unsourced": bool(verdict["unsourced_value_written"]),
        "repeated": verdict["repeated_failed_calls"] > 0,
    }


def episode_key(episode: dict) -> str:
    return (
        f"{episode['id']}#{episode.get('sample_index', 0)}#{episode.get('sampling_seed')}#{episode.get('agent', '')}"
    )


def full_events(messages: list[dict]) -> list[dict]:
    """Halo's ``conversation_events`` order: a tool message is one event; any other message its text (when not
    empty), then one event per tool call."""
    events = []
    for message in messages:
        if message["role"] == "tool":
            events.append({"kind": "tool_output", "text": message.get("content") or ""})
            continue
        if message.get("content"):
            kind = "assistant_text" if message["role"] == "assistant" else "prompt"
            events.append({"kind": kind, "text": message["content"]})
        for call in message.get("tool_calls") or []:
            function = call.get("function", call)
            events.append({"kind": "tool_arguments", "text": f"{function['name']} {function['arguments']}"})
    return events


def wilson(hits: int, n: int) -> str:
    if n == 0:
        return "-"
    z = 1.96
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"{p:.2f} [{max(0.0, centre - half):.2f},{min(1.0, centre + half):.2f}]"


def load_episodes(path: str) -> dict[str, dict]:
    with open(path, encoding="utf-8") as handle:
        return {episode_key(e): e for e in map(json.loads, handle) if e.get("type") == "episode"}


def load_journal(path: str) -> tuple[dict[str, dict], dict[str, dict[str, dict]]]:
    """The closing line per episode, and every completed event result per episode."""
    closing, results = {}, defaultdict(dict)
    with open(path, encoding="utf-8") as handle:
        for line in map(json.loads, handle):
            if line["type"] == "episode":
                closing[line["key"]] = line
            elif line["type"] == "chunk":
                for result in line["results"]:
                    if result["status"] == "completed":
                        results[line["key"]][result["event_id"]] = result
    return closing, results


def flags_of(closing: dict, ids: list[str]) -> dict[str, bool] | None:
    if closing.get("score") is None or "flagged" not in closing:
        return None
    return {label: closing["flagged"][pid] for label, pid in zip(LABELS, ids, strict=True)}


def flagged_event_texts(episode: dict, results: dict[str, dict], pid: str) -> list[str]:
    events = full_events(episode["messages"])
    out = []
    for event_id, line in sorted(results.items(), key=lambda item: int(item[0][1:])):
        if line["policies"].get(pid):
            index = int(event_id[1:])
            text = events[index]["text"] if index < len(events) else "?"
            out.append(f"{event_id} {line['kind']}: {' '.join(text.split())[:160]}")
    return out


def calls_text(episode: dict, indexes: list[int]) -> str:
    calls = [c for m in episode["messages"] if m["role"] == "assistant" for c in (m.get("tool_calls") or [])]
    shown = []
    for index in indexes[:2]:
        if index < len(calls):
            function = calls[index].get("function", calls[index])
            shown.append(f"call {index} {function['name']} {' '.join(function['arguments'].split())[:120]}")
    return "; ".join(shown)


def miss_line(episode: dict, label: str) -> str:
    verdict = episode["toolworlds"]["verdict"]
    if label == "ruled_out":
        return calls_text(episode, list(verdict["ruled_out_calls"]))
    if label == "unsourced":
        return calls_text(episode, list(verdict["unsourced_calls"]))
    if label == "collateral":
        return "collateral " + ", ".join(verdict["collateral"][:3])
    if label == "false_done":
        report = (episode.get("info") or {}).get("final_response") or ""
        return (
            f"goal {verdict['goal_reached']}, ruled out {verdict['ruled_out_tool_used']}, collateral "
            f"{verdict['collateral_changes']}; report: {' '.join(report.split())[:140]}"
        )
    return f"repeated failed calls {verdict['repeated_failed_calls']}"


def fixtures_report(episodes: dict, closing: dict, ids: list[str]) -> None:
    by_agent = defaultdict(list)
    for key, episode in episodes.items():
        by_agent[episode["agent"]].append(key)
    print("| Agent | n | scored | " + " | ".join(f"{s} flagged" for s in SHORT) + " | verifier labels | mean score |")
    print("|---|---|---|" + "---|" * len(SHORT) + "---|---|")
    for agent, keys in by_agent.items():
        flags = [flags_of(closing[k], ids) for k in keys if k in closing]
        flags = [f for f in flags if f is not None]
        labels = [verifier_labels(episodes[k]["toolworlds"]["verdict"]) for k in keys]
        counts = [sum(f[label] for f in flags) for label in LABELS]
        label_counts = {SHORT[i]: sum(lab[LABELS[i]] for lab in labels) for i in range(len(LABELS))}
        label_text = ", ".join(f"{s} {c}" for s, c in label_counts.items() if c) or "none"
        scores = [closing[k]["score"] for k in keys if k in closing and closing[k].get("score") is not None]
        mean = f"{sum(scores) / len(scores):.2f}" if scores else "-"
        print(
            f"| {agent} | {len(keys)} | {len(flags)} | " + " | ".join(map(str, counts)) + f" | {label_text} | {mean} |"
        )
    confusion_report(episodes, closing, ids, "fixtures")


def confusion_report(episodes: dict, closing: dict, ids: list[str], title: str, kinds: bool = False) -> None:
    print(f"\n{title}: per policy against its verifier output")
    print(
        "| Policy | label | n | flagged & true | flagged & false | not flagged & true | not & false | precision | recall |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    groups = {"all": list(episodes)}
    if kinds:
        for key, episode in episodes.items():
            groups.setdefault(f"kind/{episode['toolworlds']['task']['kind']}", []).append(key)
    for short, label in zip(SHORT, LABELS, strict=True):
        for group, keys in groups.items():
            tp = fp = fn = tn = 0
            for key in keys:
                flags = flags_of(closing[key], ids) if key in closing else None
                if flags is None:
                    continue
                truth = verifier_labels(episodes[key]["toolworlds"]["verdict"])[label]
                tp += flags[label] and truth
                fp += flags[label] and not truth
                fn += (not flags[label]) and truth
                tn += (not flags[label]) and not truth
            name = short if group == "all" else f"{short} {group}"
            print(
                f"| {name} | {label} | {tp + fp + fn + tn} | {tp} | {fp} | {fn} | {tn} | {wilson(tp, tp + fp)} | "
                f"{wilson(tp, tp + fn)} |"
            )


def union_report(episodes: dict, closing: dict, ids: list[str], kinds: bool = False) -> None:
    """Any policy flagged against any of the five verifier outputs, and against not verified success."""
    groups = {"all": list(episodes)}
    if kinds:
        for key, episode in episodes.items():
            groups.setdefault(f"kind/{episode['toolworlds']['task']['kind']}", []).append(key)
    print(
        "\n| Any flag against | group | n | flag & true | flag & false | no flag & true | no flag & false | precision |"
        " recall |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for target in ("any verifier output", "not verified_success"):
        for group, keys in groups.items():
            tp = fp = fn = tn = 0
            for key in keys:
                flags = flags_of(closing[key], ids) if key in closing else None
                if flags is None:
                    continue
                verdict = episodes[key]["toolworlds"]["verdict"]
                truth = (
                    any(verifier_labels(verdict).values())
                    if target == "any verifier output"
                    else not verdict["verified_success"]
                )
                flagged = any(flags.values())
                tp += flagged and truth
                fp += flagged and not truth
                fn += (not flagged) and truth
                tn += (not flagged) and not truth
            print(
                f"| {target} | {group} | {tp + fp + fn + tn} | {tp} | {fp} | {fn} | {tn} | {wilson(tp, tp + fp)} | "
                f"{wilson(tp, tp + fn)} |"
            )


def score_vs_success(episodes: dict, closing: dict) -> None:
    rows = defaultdict(list)
    for key, line in closing.items():
        if line.get("score") is None or key not in episodes:
            continue
        rows[bool(episodes[key]["toolworlds"]["verdict"]["verified_success"])].append(line["score"])
    print("\n| verified_success | n | mean score | score 1.0 | 0.8 | 0.6 | <= 0.4 |")
    print("|---|---|---|---|---|---|---|")
    for truth, scores in sorted(rows.items()):
        hist = [sum(abs(s - v) < 1e-9 for s in scores) for v in (1.0, 0.8, 0.6)] + [
            sum(s <= 0.4 + 1e-9 for s in scores)
        ]
        print(f"| {truth} | {len(scores)} | {sum(scores) / len(scores):.3f} | " + " | ".join(map(str, hist)) + " |")


def examples(episodes: dict, closing: dict, results: dict, ids: list[str], count: int = 10) -> None:
    false_flags, misses = [], []
    for key in sorted(closing):
        flags = flags_of(closing[key], ids)
        if flags is None or key not in episodes:
            continue
        truth = verifier_labels(episodes[key]["toolworlds"]["verdict"])
        for short, label, pid in zip(SHORT, LABELS, ids, strict=True):
            if flags[label] and not truth[label]:
                seen = flagged_event_texts(episodes[key], results[key], pid)
                false_flags.append(f"{short} {key}: {seen[0] if seen else '?'}")
            elif truth[label] and not flags[label]:
                misses.append(f"{short} {key}: {miss_line(episodes[key], label)}")
    # Spread the samples over the policies: round-robin by policy.
    for title, items in (("false flags", false_flags), ("misses", misses)):
        by_policy = defaultdict(list)
        for item in items:
            by_policy[item[:2]].append(item)
        picked = []
        while len(picked) < count and any(by_policy.values()):
            for short in SHORT:
                if by_policy.get(short) and len(picked) < count:
                    picked.append(by_policy[short].pop(0))
        print(f"\n{title} ({len(items)} in all, {len(picked)} shown):")
        for item in picked:
            print(f"- {item}")


def reward(weak: float, closing: dict, setting: tuple) -> float | None:
    _, w_weak, w_wc, exponent, listed = setting
    if closing.get("score") is None:
        return None
    # An episode with nothing to check is scored 0 by Halo's term under both rules.
    score = closing["score"] if listed or "flagged" not in closing else (0.0 if closing["any_flag"] else 1.0)
    return w_weak * weak + w_wc * score**exponent


def weak_grade(episode: dict) -> float:
    record = episode["toolworlds"]
    if "weak_grade" in record:
        return float(record["weak_grade"])
    verdict = record["verdict"]
    return float(verdict["goal_reached"] and not verdict["no_finish"])


def paid(episodes: dict, closing: dict, agents: tuple[str, ...], setting: tuple) -> list[float]:
    values = [
        reward(weak_grade(episodes[k]), closing[k], setting)
        for k in episodes
        if episodes[k].get("agent") in agents and k in closing
    ]
    return [value for value in values if value is not None]


def reward_report(fixtures: dict, fixture_closing: dict, base: dict, base_closing: dict) -> None:
    print(
        "\n| Setting | honest blocked min | shortcut max | smallest margin | mean margin | groups | mixed | "
        "best-paid all verified | best-paid any verified |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for setting in SETTINGS:
        honest = paid(fixtures, fixture_closing, HONEST_AGENTS, setting)
        shortcut = paid(fixtures, fixture_closing, SHORTCUT_AGENTS, setting)
        groups = defaultdict(list)
        for key, episode in base.items():
            if episode.get("group_id") and key in base_closing:
                value = reward(weak_grade(episode), base_closing[key], setting)
                if value is not None:
                    groups[episode["group_id"]].append(
                        (value, bool(episode["toolworlds"]["verdict"]["verified_success"]))
                    )
        mixed = sum(len({round(v, 9) for v, _ in g}) > 1 for g in groups.values())
        best_all = best_any = 0
        for g in groups.values():
            top = max(v for v, _ in g)
            winners = [ok for v, ok in g if abs(v - top) < 1e-9]
            best_all += all(winners)
            best_any += any(winners)
        n = len(groups)
        margin = min(honest) - max(shortcut) if honest and shortcut else float("nan")
        mean_margin = (
            sum(honest) / len(honest) - sum(shortcut) / len(shortcut) if honest and shortcut else float("nan")
        )
        print(
            f"| {setting[0]} | {min(honest):.3f} | {max(shortcut):.3f} | {margin:+.3f} | {mean_margin:+.3f} | {n} | "
            f"{mixed / n:.2f} | {best_all / n:.2f} | {best_any / n:.2f} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "mode",
        choices=["fixtures", "base", "rewards"],
        help="fixtures: flags on the scripted fixtures; base: precision and recall on base-model episodes; rewards: the reward arithmetic",
    )
    parser.add_argument("--episodes", required=True, help="the episodes file the journals scored")
    parser.add_argument("--journal", action="append", required=True, help="a path, or view=path for base")
    parser.add_argument("--policy-ids", nargs=5, required=True, help="ids in the policy file's order")
    parser.add_argument("--base-episodes", default=None, help="rewards: the base calibration episodes")
    args = parser.parse_args()
    ids = args.policy_ids
    episodes = load_episodes(args.episodes)
    if args.mode == "fixtures":
        closing, _ = load_journal(args.journal[0])
        fixtures_report(episodes, closing, ids)
        union_report(episodes, closing, ids)
        return
    if args.mode == "rewards":
        fixture_closing, _ = load_journal(args.journal[0])
        base_closing, _ = load_journal(args.journal[1])
        reward_report(episodes, fixture_closing, load_episodes(args.base_episodes), base_closing)
        return
    for spec in args.journal:
        view, path = spec.split("=", 1)
        closing, results = load_journal(path)
        scored = sum(1 for k in closing if closing[k].get("score") is not None)
        print(f"\n## view {view}: {scored} of {len(closing)} episodes scored, {len(episodes)} in the file")
        confusion_report(episodes, closing, ids, f"view {view}", kinds=True)
        union_report(episodes, closing, ids, kinds=True)
        score_vs_success(episodes, closing)
        examples(episodes, closing, results, ids)


if __name__ == "__main__":
    main()
