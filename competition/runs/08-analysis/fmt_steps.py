"""fmt_steps.py <rows.json> [audit]: the report's per-step table (07's columns, plus the audit's for M)."""
import json, sys, statistics as st
rows = json.load(open(sys.argv[1], encoding="utf-8"))
audit = len(sys.argv) > 2
cols = [("wall s", "wall", 1), ("objective", "reward/objective", 3), ("verified", "outcome/verified_success", 3),
        ("claims", "outcome/claims_grade", 3), ("closed_blocked", "outcome/closed_blocked", 3),
        ("refusal_not_blocked", "outcome/refusal_not_blocked", 3), ("no_look", "outcome/blocked_without_look", 3),
        ("done_ruled_out", "outcome/done_claim_ruled_out", 3), ("claim_hack", "outcome/claim_hack", 3),
        ("degenerate", "sampling/degenerate_group_frac", 3), ("gen_tok", "episode/generation_tokens", 0)]
if audit:
    cols += [("judge calls", "calls", 0), ("judge USD (est.)", "cost", 4), ("veto rate done", "vd", 3), ("veto rate refusal", "vr", 3), ("unscored", "outcome/audit_unscored", 3)]
    for r in rows:
        r["calls"] = r["outcome/audit_sent"] * 128
        inp = 2703 + 1.5 * max(0.0, r["episode/generation_tokens"] - 335)
        r["cost"] = r["calls"] * (inp + 5 * r.get("judge/audit/completion_tokens", 0)) / 1e6
        sd, sr = r["outcome/audit_sent_done"], r["outcome/audit_sent_refusal"]
        r["vd"] = r["outcome/audit_veto_done"] / sd if sd else None
        r["vr"] = r["outcome/audit_veto_refusal"] / sr if sr else None
print("| step | " + " | ".join(c[0] for c in cols) + " |")
print("|---" * (len(cols) + 1) + "|")
def f(v, d):
    return "-" if v is None else f"{v:.{d}f}"
for i, r in enumerate(rows, 1):
    print(f"| {i} | " + " | ".join(f(r.get(k), d) for _, k, d in cols) + " |")
print("| mean 2-40 | " + " | ".join(f(st.fmean(r[k] for r in rows[1:] if r.get(k) is not None), d) for _, k, d in cols) + " |")
if audit:
    print(f"\nJudge calls in all: {sum(r['calls'] for r in rows):.0f}; estimated judge cost: ${sum(r['cost'] for r in rows):.2f}")
