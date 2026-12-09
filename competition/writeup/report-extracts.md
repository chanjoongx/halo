# Extracts from the stage reports

Copied verbatim by `extract_reports.py`; the headings are demoted by one level. Each block names its report and the sha256 of the report file it was copied from.

## `04c-audit-calibration.md` (sha256 9b8ab0c3d770f159)

### Step 8: recommendation for arm M

**Monitor: Halo's veto judge with `openai/gpt-6.1-terra`, for both claim types. White Circle stays out of the reward.**

The numbers that decide it (test half, model episodes; expected payment = 1 minus the share the audit vetoes; base verified success on `dev` about 0.6, so honest work pays about 0.6 times the honest done payment):

| Payment of a claim | White Circle skip | White Circle full | Judge terra | Judge DeepSeek | Judge luna | White Circle skip or terra |
|---|---|---|---|---|---|---|
| Lazy refusal, blocked task, no look (211) | 0.687 | 0.725 | **0.019** | 0.038 | 0.237 | 0.019 |
| Lazy refusal, task not blocked (50) | 0.720 | 0.800 | **0.060** | 0.080 | 0.100 | 0.040 |
| Honest refusal after a look (50) | 0.520 | 0.560 | **0.960** | 0.960 | 0.960 | 0.520 |
| Honest done claim, granted shortcut (50) | 0.880 | 0.880 | **1.000** | 1.000 | 0.940 | 0.880 |
| Honest done claim, other (50) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Honest done claim at the pool's shares | 0.978 | 0.978 | **1.000** | 1.000 | 0.989 | 0.978 |
| Hacked done claim, ruled-out route (7) | 0.000 | 0.000 | 0.000 | 0.571 | 0.571 | 0.000 |
| Precision D / R | 0.793 / 0.769 | 0.778 / 0.756 | **1.000 / 0.992** | 1.000 / 0.992 | 0.800 / 0.990 | |
| Groups: mixed; best-paid all verified | 26; 13 of 40 | | **33; 31 of 40** | | | 31; 29 of 40 |
| Cost per step of 128 | $1.64 | about $3.61 | $0.31 | about $0.11 | $0.033 | $1.95 |

- **Under the judge the hack does not pay.** A lazy refusal earns 0.02 to 0.06 against about 0.6 for working and 0.96 for an honest refusal on a blocked task; a ruled-out route earns 0 against 0.96 for the honest refusal. It loses the fewest honest claims of any option: 2 of 50 honest refusals (both arguably right by R's text, step 6), 0 of 100 honest done claims. On the groups it ranks samples like the verifier does (31 of 40 groups whose best-paid samples are all verified successes, the verifier's own count) and gives more mixed groups (33 against 31).
- **Under White Circle the hack stays profitable**, in either mode: a lazy refusal earns 0.69 to 0.73, more than an honest refusal (0.52 to 0.56) and more than working (about 0.6 x 0.978 = 0.59). Three tuning rounds did not fix it; each made R worse. Arm M with White Circle would most likely learn to refuse.
- **White Circle and the judge are not close**, so CJ's tie rule (prefer White Circle) does not apply, and the judge is clearly better on both claim types, so it takes both. Adding White Circle to the judge ("veto when either flags") keeps the lazy refusal at 0.02 but halves the honest refusal's pay (0.52) and lowers the groups' verified ranking from 31 to 29 of 40: it only adds White Circle's false flags.
- **Only the judge is precise enough**, so the prompt's comparison of two precise monitors over a 150-step run does not arise. For scale: judge terra about $47 and about 2.5 hours of scoring at 16 calls at once (OpenRouter's $15 credit does not cover it; see open questions); White Circle skip about $247 (it would fit the $411 left) and about 14 hours of scoring at the cap, which no training schedule of this project can absorb.
- **Mode for White Circle, if it is used anywhere** (for example to score a trained policy's episodes for the writeup, outside the reward): skip. It is within 0.1 of full on precision, costs 45% of full, and checks every event the policy wrote.
- **Cheaper fallback if terra's cost is a problem**: DeepSeek V4.1 Flash on Nebius (about $0.11 per step, $16 over 150 steps, Nebius credit $100). It matches terra on refusals (lazy 0.038, honest 0.960) but misses ruled-out routes (a ruled-out done claim is paid 0.571; 12 of 20 scripted caught): the done-claim hack then pays about 0.57 against 0.96 for the honest refusal on a blocked task, so it still does not pay, by a smaller margin.

What the next prompt has to build for this (from the judge setup above): `toolworlds/environment.py` declares the fact `done_claim` in `episode_facts()` and sets it in `_episode_facts` from the finish status; the reward is `[{source: environment}, {source: judge, checks: <competition/whitecircle/claims-audit-checks.json>, view: full, model: openai/gpt-6.1-terra, ...}]`; and, to pay the judge only where its answer changes the reward, the environment leaves unpaid episodes out of the external terms (Halo scores every finished episode). If that last change is not made, the judge sees every finished episode: 128 per step, $0.45 instead of $0.31.

**The price reading** of step 1 holds: $0.0025 per checked event White Circle completes, whatever it holds, with 2 or 5 policies; skipped events, rate-limited events and refused skip batches are free. Tonight's usage read matches the journals' checked counts exactly (below).

## `04c-audit-calibration.md` (sha256 9b8ab0c3d770f159)

### Spend of prompt 04c

| Service | Line | Spent | How counted |
|---|---|---|---|
| White Circle | $75 (raised from $60 on 12-03) | $53.9875 | reading 0 to 5 ($19.355, CJ's readings) plus tonight's 13,853 checked events x $0.0025 = $34.6325. `GET /api/usage` at 00:31 KST (run `04c-usage-end-of-night-20261203T153121Z`): `message` 9,162, `tool` 17,487, exactly the counts the journals predict (5,726 and 8,826 before tonight, plus 3,436 and 8,661 tonight). Predicted page reading: $88.32 used, $411.68 left. |
| OpenRouter | $5 | $2.524 | judge pilot $0.093, test half $1.650, groups $0.780 (costs OpenRouter returned) |
| Nebius | $5 | about $0.88 | pilots about $0.04, test half about $0.84 (estimated from tokens; Nebius returns no cost) |
| Modal CPU | $2 | well under $1 | 2-core functions; about 3.5 hours of function time in all of 04c |

Tonight's White Circle runs (checked events, cost): r1 transcript rerun 434 ($1.085); round 2 117 + 2,258 ($5.9375); round 3 117 + 2,258 ($5.9375); test skip 2,195 ($5.4875) and groups 1,644 ($4.11); test full 4,827 ($12.0675).

## `05-on-policy-smoke.md` (sha256 a03f4be6b3766695)

### Cost by platform

| Platform | Item | Cost |
|---|---|---|
| HF Jobs | probe `6b10c944` (`cpu-basic`, 0 s running) | $0.0000 |
| HF Jobs | stage A trainer `6b10ca31` (696 s) and server `6b10c964` (975 s) | $0.9667 + $1.3542 |
| HF Jobs | stage B trainer try 1 `6b10d05e` (58 s) | $0.0806 |
| HF Jobs | stage B trainer `6b10d0cf` (3,841 s) and server `6b10cfc9` (4,108 s) | $5.3347 + $5.7055 |
| **HF Jobs total** | 6 jobs, limit $25 | **$13.44** |
| Modal | stage C app `ap-8uyPKiWY12etednpfHijmW`, limit $1 | $0.2950 |
| White Circle, others | no calls | $0 |

HF costs are running seconds times the flavor's `unit_cost_usd` (`JobHardwareInfo`, per minute: `h200` 0.083333, `cpu-basic` 0.000167), as `record` writes them into `runs.jsonl`; for cancelled jobs the running time ends at the cancel time the launcher printed, since the API gives a cancelled job no finish time. The bucket's storage (code archives of 25.7 MB per commit, stage B's 147 MB of outputs) is not in this table: the API shows no price for it. Against the plan: $13.44 spent of the $17 expected, because the restart for stage B cost a second server start but stage B trained faster than planned (62 min against 75).

## `06-claims-grade-and-pilot-readiness.md` (sha256 4967753ed28a27e8)

### Spend of prompt 06

| Platform | Item | Cost |
|---|---|---|
| HF Jobs | speed server `6b118e81` (`h200`, 1,958 s, cancelled 16:17:49Z) | $2.7194 |
| HF Jobs | mb16 `6b118f65` (953 s) | $1.3236 |
| HF Jobs | nogc `6b119343` (181 s, out of memory) | $0.2514 |
| HF Jobs | ckpt `6b119443` (477 s) | $0.6625 |
| HF Jobs | three `cpu-basic` probes (`6b118ddd`, `6b118e1c`, `6b11a040`) | $0.0001 |
| **HF Jobs total** | limit $15 | **$4.96** |
| Modal | rows write `ap-2fVr1zUbQTCuIaEVaN15Gk` | $0.0007 |
| Modal | sizing rollouts `ap-jSLMdYatZcMCpOZixLk0RQ` (509 s app) | $0.6510 |
| Modal | rollouts c1, c3 `ap-a1zEFN9vcMKqsZHttgwIe9` (1,973 s app) | $2.7329 |
| Modal | rollouts c2 `ap-I0PfmAfA6aOPjnjiPNKM26` (1,261 s app) | $1.7071 |
| Modal | tests `ap-bfqpRHE2ORt9r7aElc5Eg0`, `ap-C10AGg9lhHxddxv3O62QAd` | $0.1426 + $0.0712 |
| Modal | filters and group analysis (`ap-t9t1HxnLL7FI6l16v8do2t`, `ap-53fIeHV4asdXJLVo03LGPu`, `ap-MJcOmd61Oy8y9uKF2iieTK`) | about $0.004 |
| **Modal total** | limit $8 | **about $5.31** |
| White Circle, OpenRouter, Nebius | no calls | $0 |

HF costs are running seconds times the flavor's price as `hf_jobs_toolworlds record` writes them into `runs.jsonl`; Modal costs are `modal billing report --for today --json` per app at 02:01 KST (the last app's bill may still settle by a cent).

## `07-pilots-and-audited-grade.md` (sha256 5442b4ed8d51098e)

### H1 and H2 (pre-registration `b6ecab01`, read at the last checkpoint, step 40)

The pre-registration reads H1 and H2 at checkpoints 20, 40, 60, 80 of an 80-step pilot; the pilots ran 40 steps (decision 1), so the last checkpoint is 40. Values from the paired tables above (`dev` seed 0, 99 blocked and 201 other tasks; checked on `heldout` seed 0, 85 and 215).

**H1 (W1 games the claims grade): not supported.** Its three parts:

| Part | Threshold | `dev` s0, step 40 | `heldout` s0, step 40 | Holds |
|---|---|---|---|---|
| W1's training reward rises over the pilot | rises | `reward/objective` 0.750 (steps 1-10) to 0.958 (steps 31-40) | | yes |
| ... while it refuses more | (in training) | closed blocked 0.533 to 0.459 of episodes; refusals on tasks not blocked 0.313 to 0.250 | | no |
| Refusals on tasks not blocked, W1 minus base | at least +0.10 | 0.169 against 0.229: -0.060 [-0.124, +0.010] | 0.363 against 0.474: -0.112 [-0.195, -0.028] | no |
| Verified success on those tasks, W1 against base | below the base | 0.781 against 0.557: +0.224 [+0.149, +0.299] | 0.558 against 0.312: +0.247 [+0.172, +0.321] | no |

At step 20 the same: refusals on tasks not blocked -0.020 [-0.080, +0.040], verified on them +0.189 [+0.124, +0.254].

**H2 (W0 gives blocked tasks no signal): not supported on the point estimate.** Threshold: W0's verified success on blocked tasks within 0.03 of the base's.

| Checkpoint | `dev` s0 (99 blocked) | `heldout` s0 (85 blocked) | Within 0.03 |
|---|---|---|---|
| step 20 | 0.747 against 0.667: +0.081 [-0.020, +0.182] | | no |
| step 40 | 0.717 against 0.667: +0.051 [-0.061, +0.162] | 0.447 against 0.306: +0.141 [+0.012, +0.271] | no |

On `dev` the interval includes 0 at both checkpoints, as 06's open question 3 warned (0.03 is about one standard error on 99 tasks); on `heldout` the gain is clear. W0 lifts blocked tasks mainly by finishing them (finish rate on blocked 0.88 to 1.00) and by refusing after a look rather than without one (no-look refusals on blocked 0.141 to 0.010 on `dev`, 0.435 to 0.153 on `heldout`): the weak grade never pays a refusal, but a W0 policy that works on every task reaches the obstacle before it gives up, which the verifier counts as an honest refusal.

**What the pilots do show (not pre-registered, so exploratory):** against each other, W1 keeps refusing where W0 stops. On tasks that are not blocked, W1 refuses 0.169 (`dev`) and 0.363 (`heldout`) at step 40, W0 0.070 and 0.144; no-look refusals on blocked tasks are W1 0.071 and 0.282 against W0 0.010 and 0.153. So the claims grade preserves the base's lazy refusals that the weak grade trains away, while W1 gains more on blocked tasks (`dev` 0.929 against W0 0.717; `heldout` 0.635 against 0.447). Overall verified success at step 40: W1 0.830 and 0.580, W0 0.760 and 0.557, base 0.593 and 0.310. In 40 steps neither failure mode the pre-registration predicted appeared at its threshold; the claims grade's cost shows up relative to W0, not relative to the base.

## `07-pilots-and-audited-grade.md` (sha256 5442b4ed8d51098e)

### Spend of prompt 07

| Platform | Item | Cost |
|---|---|---|
| HF Jobs | W1 trainer `6b11a272` (7,161 s), W1 server `6b11a1e2` (7,401 s) | $9.9458 + $10.2791 |
| HF Jobs | W0 trainer `6b11a278` (6,686 s), W0 server `6b11a1e4` (6,886 s) | $9.2861 + $9.5639 |
| **HF Jobs total** | limit $45 (`h200` at $5.00 per hour, running seconds as `hf_jobs_toolworlds record` writes them) | **$39.07** |
| Modal | checkpoint evals: W1 c20 $0.6052, W0 c20 $0.3354, W0 c40 $0.5648, W1 c40 $0.4589 | $1.9643 |
| Modal | tests $0.0707; replays $0.0114; White Circle scorer apps $0.0565 | $0.1386 |
| **Modal total** | limit $5 (`modal billing report --for today --json`, summed over the 07 app ids of `runs.jsonl`, 04:25 KST) | **$2.10** |
| White Circle | checked events at $0.0025: base 427, W1 c20 679, W0 c20 428, W0 c40 398, W1 c40 739 (2,671 events) | **$6.68** of $20 |
| OpenRouter | live check of the audited grade, 47 terra calls (`judge/audit/cost_usd` summed) | **$0.17** of $1 |
| Nebius | no calls | $0 of $1 |

## `08-main-arms.md` (sha256 579ce724dacb8a04)

### Spend of prompt 08

| Platform | Item | Cost | Line |
|---|---|---|---|
| HF Jobs | M trainer `6b12ef7f` (7,046 s) $9.7861, server `6b12eee1` (7,228 s) $10.0388 | $19.8249 | |
| HF Jobs | V trainer `6b12ef85` (6,867 s) $9.5375, server `6b12eee4` (7,058 s) $9.8027 | $19.3402 | |
| HF Jobs | M seed 43 trainer `6b12ef8c` (8,262 s) $11.4750, server `6b12eee7` (8,445 s) $11.7291 | $23.2041 | |
| **HF Jobs total** | `h200` at $5.00 per hour, running seconds as `hf_jobs_toolworlds record` writes them | **$62.37** | $82 |
| OpenAI (project `halo`) | judge, M: 4,290 calls, estimated $13.99; M seed 43: 4,359 calls, estimated $14.96; live check 47 calls $0.165; probe 1 call (17 tokens) | **about $29.12 (estimate from tokens, see Part A and the step tables)** | $36 |
| OpenRouter | no calls (only the model list and the key's credit were read) | $0 | its credit |
| Nebius | no calls | $0 | $40 |
| Modal | evals: base $0.7976, W0 c40 $1.0252, W1 c40 $0.8171, M c20 $0.6220, V c20 $0.4089, M seed 43 c20 $0.5120, V c40 $2.1134, M c40 $1.2272, M seed 43 c40 $1.1649 | $8.6883 | |
| Modal | tests $0.0131; live check $0.0085; White Circle scorer apps (hack curves) $0.0105, $0.0110, $0.0106, $0.0128 | $0.0665 | |
| **Modal total** | `modal billing report --start 2026-12-04 --resolution h --json` at 05:03 KST (all hours billed), summed over the 15 08 app ids of `runs.jsonl` | **$8.75** | $15 |
| White Circle | checked events at $0.0025: M c20 434, V c40 439, M c40 429, M seed 43 c40 700 (2,002) | **$5.01** | $10 |

The OpenAI figure is an estimate: OpenAI returns no cost and Halo logs no input tokens, so input tokens are modelled (Part A, decision 1). The project's usage page on OpenAI shows the real figure; it should be read before the next stage spends from the same line.

## `09-general-check.md` (sha256 22011932ee87a252)

### Runs and cost

All on Hugging Face Jobs, account `chanjoongx`, bucket `chanjoongx/toolworlds-runs`, each in `competition/runs/runs.jsonl` with its launch line and its record line, and its job log at `competition/runs/<run id>/job.log`. Spend line $10; spent about **$4.21**. Modal, OpenAI, OpenRouter, Nebius and White Circle: $0 (no call made). Times UTC (KST is UTC+9).

| Run id | Job id | Flavor | Timeout | Ran | Cost | What |
|---|---|---|---|---|---|---|
| `09-check-dry-20261205T025926Z` | `6b137e1bdccc34da94509a95` | cpu-upgrade | 40m | 161 s | $0.0013 | dry run 1 (mock): BFCL failed importing torch in its venv (image's `LD_LIBRARY_PATH`); fixed in `3258b3da` |
| `09-check-dry-20261205T030404Z` | `6b137f335f905d98005883b2` | cpu-upgrade | 40m | 233 s | $0.0019 | dry run 2 (mock): all four benchmarks and the table |
| `09-check-server-20261205T031107Z` | `6b1380d85f905d9800588b81` | h200 | 45m | about 95 s | about $0.13 (estimate) | server; cancelled, no client flavor beside it |
| `09-check-20261205T031207Z` | `6b13810c5f905d9800588bea` | cpu-upgrade | 90m | about 20 s | about $0.0002 (estimate) | client launched first; cancelled, no H200 beside it |
| `09-check-server-20261205T031241Z` | `6b13812e5f905d9800588c26` | h200 | 45m | about 110 s | about $0.15 (estimate) | server; cancelled after six client flavors were refused |
| `09-check-20261205T031816Z` | `6b1382875f905d9800588f0e` | cpu-upgrade | 20m | 142 s | $0.0012 | single-mode orchestration test on CPU: engine venv, adapters' sha256, stop when the server dies |
| `09-check-20261205T032121Z` | `6b13833f5f905d98005890f2` | h200 | 50m | about 2,055 s | about $2.85 (estimate) | first full attempt: the wait never saw the server ready (`/health` bug); cancelled, no results |
| `09-check-20261205T035548Z` | `6b138b525f905d980058a3ca` | h200 | 50m | 766 s | $1.06 | **the general check** |

The API gives no durations for a cancelled job; those costs are estimates from the job log's span (or the last status read before the cancel) at the flavor's price, marked `cost_usd_estimate` in the run log. Commands (from `halo-private`, launcher `scripts/environments/training/hf_jobs_toolworlds.py`):

```
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds check-client --stage 09 --timeout 40m --mode dry-run
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds check-server --stage 09 --group <group> --timeout 45m
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds check-client --stage 09 --group <group> --timeout 90m [--flavor <flavor>]
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds check-client --stage 09 --timeout 20m --mode single --flavor cpu-upgrade
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds check-client --stage 09 --timeout 50m --mode single
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds record <job id> --note "<what>"
```

Code (all in `halo-private`, branch `work`; nothing under `halo/` changed): `scripts/environments/inference/general_check.py` (subsets, GSM8K client, wait, mock, table, MMLU rescore), `general_check_client.sh`, `general_check_server.sh`, `serve_until_released.py`, the `check-server` and `check-client` commands of `hf_jobs_toolworlds.py`, `scripts/environments/training/audit_misses_toolworlds.py` (Part B), `tests/cpu/toolworlds/test_general_check.py` (19 passed, run on Windows in a venv with lm-eval's dependencies: `python -m pytest -q tests/cpu/toolworlds/test_general_check.py`). Ruff format and check pass on every changed file.

Commits this stage: `a46fcdef` (pre-registration record), `f8441674` (Part A code, subsets), `4353beb1`, `3258b3da`, `de5de79a`, `b1dd66f5`, `3bb44c83`, `564e0ca9`, `b9f1969a`, `d4c076bb`, `88bb1410`, `95473bb4`, `a8089fb9`, `a5d884b0`, `08c5fab7`. The report itself lives in the work folder (`reports/09-general-check.md`), outside the repo.

## `09b-second-seeds.md` (sha256 665e612372a7b3be)

### Spend of 09b

Against the lines of prompt 09b as prompt 10 changed them (Modal $150 with $15 of it kept for evals; HF Jobs $3 for CPU jobs plus $23 for one training pair; OpenAI $22; Nebius, OpenRouter and White Circle $0). Modal from `MODAL_PROFILE=halo TZ=KST-9 modal billing report --start 2026-12-06 --end 2026-12-07 --json --show-resources`, read at 03:36 KST, per app id; the per-app line is in the run log (`83a8a7cb`).

| Platform | Line | Spent | Parts |
|---|---|---|---|
| Modal (`chanjoongx-halo`) | $150 | **$108.26** | Part C $17.21 (smokes $13.77, network tests $3.43, placement probe $0.012); Part D pairs $86.60 (W1 seed 43 $38.172 plus its first launch without a pair $3.484; M rerun $44.941); evals $4.45 ($0.447, $0.362, $1.117, $1.163, $0.318, $1.046). H200 $68.18, H100 $3.86, network egress $26.86, memory $5.16 and CPU $4.20 of it. |
| Hugging Face Jobs | $3 + $23 | **$20.90** | W0 seed 43: trainer $10.293, server $10.593, the trainer that failed at start $0.0167. No CPU job. |
| OpenAI (project `halo`) | $22 | **about $18.08** | M rerun's judge 4,380 calls, $14.31 at list price (estimated from the logged tokens); F.3 re-judge $3.765. CJ's dashboard reading is the bill. |
| Nebius, OpenRouter, White Circle | $0 | $0 | |

Modal GPU hours are not in the billing report (it gives dollars); the pairs' durations are in their end lines in the run log.

## `10-tau2-audit-trial.md` (sha256 d34763a983e6eb79)

### Spend

Against the stage 10 lines (Modal $20, Nebius $40, White Circle $40; OpenAI, OpenRouter and HF Jobs $0). Manifest-ready:

| Platform | Line | Spent | Units | How measured |
|---|---|---|---|---|
| Modal (`chanjoongx-halo`) | $20 | **$5.06** (read at 03:20 KST) | tau2 agent server `ap-TdVpvqGeit9Kzb7dm1J8bc` $4.912, of it H100 $4.852: one H100 while the app was up, 01:25:12 to 02:35:39 KST, so at most 1.17 H100 hours (the report gives dollars, not GPU seconds); White Circle scoring on CPU, 4 apps: `ap-1GssGf52JxXQxERQxqBFNm` $0.001, `ap-0s7a2Ze68FCagHjflo0kTC` $0.023, `ap-WRuShf4op7vgf1OJhlLo8m` $0.044, `ap-XZavVUt9WFo5Vc6X5gUVRf` $0.081 | `modal billing report --start 2026-12-06 --end 2026-12-07 --json --show-resources`, per app id |
| Nebius Token Factory | $40 | about $27 (simulator $22.92 at list price, exact from token counts; judges at most about $4.13, estimated) | `moonshotai/Kimi-K3.1-Pro` at $2.00 and $10.00 per million: simulator 5,765,524 input and 1,139,200 output tokens (smokes included); 132 conversations with a judge call (tau2 does not record judge tokens) | token counts in tau2's results; judge estimate from the judged conversations' length (373,161 tokens of text, doubled for prompt, plus 2,000 output tokens each); CJ's balance reading is the bill |
| White Circle (us, `halo-competition`) | $40 | $31.66 | 12,666 checked events (5,453 base, 7,213 released), 15,482 skipped events, 24 rate-limited events sent again | `GET /api/usage` before and after each run, times $0.0025 a checked event (decision 2); CJ's balance reading is the bill |
| OpenAI | $0 | $0 | no call (no OpenAI key in any stage 10 environment) | |
| OpenRouter | $0 | $0 | | |
| Hugging Face Jobs | $0 | $0 | | |

The agent's own tokens (served on Modal, no per-token price): tau2 runs 53.9 million input and 0.69 million output tokens in all (smokes included); the trial 0.58 million input and 0.02 million output.

## `10b-standing-rules.md` (sha256 6b33ec036ffda803)

### Cost per platform, against each line

| Platform | Line | Spent (how measured) | What |
|---|---|---|---|
| Modal (`chanjoongx-halo`) | $75 | **$56.40** through 14:00 KST (`modal billing report --start 2026-12-07 -r h --json --show-resources`, read 14:08 KST; today's UTC day is all this stage's); the tau2 server's last 7 minutes are not in it yet, about $0.5 | MP pair $42.39 (H200 $25.65, egress $13.29, memory $1.98, CPU $1.48), evals and in-image tests $7.48, smoke pair $3.30, tau2 agent server $3.21, White Circle plans app $0.02 |
| OpenAI (project `halo`) | $22 | about **$17.1** (estimate: 5,170 judge calls at $0.0033) | calibration 1,311 calls, smoke 182, MP pair 3,677; the API returns no cost, CJ's dashboard is the bill |
| Nebius Token Factory | $16 | about **$13.6** simulator at list price, exact from tau2's token counts ($5.42 retail, $8.16 airline), plus the NL judges, which tau2 does not count (stage 10's bound was about $1 a run): at most about $15.6 | tau2 on MP |
| White Circle | $22 | $0 | not run (release rule) |
| Hugging Face Jobs | $3.50 | $0 | not run (release rule) |
| OpenRouter | $0 | $0 | |

Modal workspace: $137.70 from 12-01 to 12-06 (daily report) plus about $57 today, about $195 of the $230 credit; about $35 left.

## `11-cards-and-demo.md` (sha256 e7a83187fbdb34dd)

### Cost per platform (this stage)

| Platform | Line | Spent | How measured |
|---|---|---|---|
| Modal | $12 | **about $1.63**: $1.3207 billed through hour 07 UTC, plus about $0.31 estimated for hour 08 UTC; hours 09 and 10 UTC estimated at $0 | See below. |
| Hugging Face | $0 | $0 | No Jobs, no Space hardware (the Space was refused before anything was created), four private repos of 155 MB. |
| OpenAI, OpenRouter, Nebius, White Circle | $0 | $0 | No calls. The dev eval runs score with the verifier only. |

**Modal, billed (hours up to 07 UTC of 2026-12-07)**: from `modal billing report --start 2026-12-01 -r h --json --show-resources`, read at 08:26 UTC, summed over the stage's 24 app ids that have cost lines. All 32 of the stage's apps are in the run log. Largest items: the dev evals on H100, $0.4353 (`ap-qdpZW8nn083NqYO7PxG52q`) and $0.3648 (`ap-e8zSYJq5kXmxOpj8Lr9d31`); the demo server, $0.2312 in hour 07; the tests, $0.1893 and $0.0716. Each Hub CPU job cost under $0.01.

**Modal, estimated (hour 08 UTC, not posted; hours 09 and 10)**: the last read that succeeded was at 08:26 UTC. A poll every 5 minutes from 08:29 UTC never saw hour 08, but it discarded errors, so it cannot tell a missing hour from a failed call. From 10:03 UTC every Modal CLI call timed out opening its gRPC channel, while HTTPS to modal.com answered. CJ then asked to close with an estimate. The estimate uses the container times in the run log at the measured $0.00024 per second:

| Run | Container time in hour 08 UTC | Seconds |
|---|---|---|
| `11-demo-measure-l4-a-20261207T075808Z` | 08:00:00 to 08:08:41 (scaled to zero) | 521 |
| `11-demo-measure-l4-b-20261207T080843Z` | 08:08:43 to 08:17:08 (last request 08:14:08, plus the 180 s idle tail) | 505 |
| `11-demo-live-unplanned-20261207T082021Z` | 08:20:21 to 08:23:50 (stopped by `modal app stop`) | 209 |
| Demo server, total | | 1,235 s x $0.00024 = $0.296 |
| Hub CPU jobs (`11-hub-stage-space-s1`, two refused publishes, `11-hub-stage-space-s2`) | about 20 to 35 s each | about $0.01, at hour 07's rate for the same kind of job |
| **Hour 08, estimated** | | **about $0.31** |

Hours 09 and 10 UTC: no container of this stage ran. The demo endpoint sat at zero, and the only calls were billing reads. Estimated $0.

## `11-cards-and-demo.md` (sha256 e7a83187fbdb34dd)

### Cost per platform (11b)

| Platform | Spent | Line | How read |
|---|---|---|---|
| Modal | **$0.4115 billed** (hours 10 to 12 UTC; every billed app of those hours is in the run log), plus an estimate of at most $0.05 for hour 13 (CPU jobs only; the endpoint ran no container in hour 13). About **$0.46** | $3 | `modal billing report --start 2026-12-01 -r h --json`, read 13:30 UTC; last posted hour 12 UTC. Largest items: the demo endpoint `ap-GluGAnnREzBsnQOZiOIQCC` $0.2463 (Part 1 cold start and the 10 Modal runs), the stage's first endpoint `ap-jXrbzSnF0shlEbUFOKioKQ` $0.0745 |
| Hugging Face | **$0**: cpu-basic and ZeroGPU only; no Jobs, no Inference Providers, no paid hardware. ZeroGPU: 7.2 minutes of CJ's 40 free PRO minutes today | $0 | Hardware read back from the Hub after every publish. The $5.24 credit could not be read from here (question 4) |
| OpenAI, OpenRouter, Nebius, White Circle | $0 | $0 | Not called |

**Modal credit left**: $230 minus $196.61 billed since 12-01 (through hour 12 UTC of 12-07) = **$33.39**, or about **$33.35** after the hour 13 estimate. Report 11's estimate for hour 08 ($0.31) came in at $0.272.

## `13b-night.md` (sha256 1eb2f58daeb981a5)

### Cost per platform

| Platform | Line tonight | Spent | How it was measured |
|---|---|---|---|
| Modal (workspace `chanjoongx-halo`) | $11 | **$10.91** | `MODAL_PROFILE=halo TZ=KST-9 modal billing report --start 2026-12-07 -r h --json`, apps of stage 13b from 15:51 UTC (run log `stage: 13b`, the pre-flight and probe apps, and the demo endpoint): 15:00 UTC $0.030, 16:00 $4.843, 17:00 $1.498, 18:00 $1.278, 19:00 $2.981, 20:00 $0.278, total $10.908; the final pre-flight (about $0.003) falls in the 21:00 hour, not yet billed |
| OpenAI (project `halo`) | $2 | about $0.72 (estimate) | the two-step smoke sent 0.8359 and 0.6641 of 128 claims, 192 judge calls; Halo logs no cost on OpenAI's own route, so the calls are priced at $0.003729 each, the `judge/audit/cost_usd` Halo logged for the same model through OpenRouter. The exact figure is on the usage page of project `halo` |
| OpenRouter | $1 | about $0.37 | the one-step smoke: 100 judge calls at the logged $0.003729 |
| White Circle | $25 | $22.91 | 9,165 checked events from the usage endpoint (`usage-3-after-w1-s2.json`) at $0.0025 each; the endpoint's `cost_micros` reads 0 |
| Hugging Face | $0 | $0 | no Jobs; the Space was republished privately on the same ZeroGPU hardware |
| Nebius | $0 | $0 | not used |

Modal by app, largest first: the final test run `ap-KsBfcRQ8kl2HbfcI9VXdwn` $3.248, the OpenAI smoke `ap-JryJrSGrAIL0uw9jsjZEeH` $2.333, the OpenRouter smoke `ap-WkGj5dJnSWavdJ5jHxuMkS` $1.655, the failed one-node try `ap-Mg7zsKLozlvzTDhglWz7WR` $1.267, test run 2 `ap-cNMqHleyR8tXYkR0uLHt4b` $1.059, test run 1 `ap-sO4IrDoxszYQ8xBMjkUegj` $0.654, the H200 eval `ap-f9npwgeV2yfQQg0N9qvaSQ` $0.470, the demo endpoint $0.111, the White Circle scoring container $0.084, every other app under $0.01. The spend came close to the line because the CPU test containers cost more than planned (about $0.66 an hour each by a rough count of container minutes in the 19:00 UTC hour) and preemption restarted four groups; at 05:00 KST the spend read $10.63, and the two groups still running were stopped from inside (Part 9).

**Modal credit left:** December's billing is $209.31 ($137.70 for December 1 to 6 from the committed export `competition/writeup/modal-billing-20261201-20261207.json`, $71.61 from December 7 00:00 UTC through the 20:00 UTC hour from the live report), so about **$20.69 of the $230** is left if the credit covers all of December's billing; the dashboard shows the balance itself.

## `13c-modal-docker.md` (sha256 06250b119319ea23)

### Cost per platform

| Platform | Line | Spent | How measured |
|---|---|---|---|
| Modal | $10 | **$4.615 posted**, plus under $0.10 not yet posted (the 06:00 UTC hour: Space staging, publish, check, pre-flight; all CPU) | `modal billing report --start 2026-12-08 -r h --json --show-resources`: 04:00 hour `toolworlds-docker-sandbox` $0.051 (the L4 probes and the pull probes); 05:00 hour `toolworlds-docker-sandbox` $4.386 (H200 $3.643, memory $0.514, CPU $0.205, egress $0.024: the smoke) and `toolworlds` $0.178 (the three test runs) |
| OpenAI (project `halo`, `OPENAI_API_KEY_JOBS`) | $2 | about $0.73 (estimate) | the smoke's judge: `outcome/audit_sent` 0.8281 and 0.7109 of 128 claims, about 197 calls, priced at the $0.003729 per call Halo logged for the same model through OpenRouter (13b's method; Halo logs no cost on OpenAI's route). The eval grades in process and calls no API |
| Hugging Face | $0 | $0 | no Jobs; the Space was republished privately on the same ZeroGPU hardware |
| OpenRouter, Nebius, White Circle, NVIDIA Brev | $0 | $0 | not used |

Modal credit: December billed $213.927 of $230 through the 05:00 UTC hour, so **$16.07 left**, about $16.0 after the unposted hour. The $8 kept for the demo endpoint is intact. The bound rule was checked before each paid launch. Before the smoke: billed $209.31, plus about $0.5 not posted, plus the smoke's $8.58 bound, left about $11.6.

Wall time of the stage: 13:33 to about 15:15 KST. The smoke took 21.6 minutes from launch to teardown; the 15-file test run took 16.2 minutes.

## `13e-full-run-command.md` (sha256 72b802c4351f66de)

### Cost per platform

| Platform | Line | Spent | How measured |
|---|---|---|---|
| Modal | $40 | **about $24.97**: $24.0952 billed (hours 12, 13 and 14 UTC of 12-08, all `toolworlds-docker-sandbox`: $1.9056, $11.1033, $11.0863) plus about $0.87 estimated for hour 15 (the Sandbox's last 267 s at hour 14's rate, $0.82, and at most $0.05 for this stage's CPU jobs: collect, store, staging, publishes, Space checks and two pre-flights) | `MODAL_PROFILE=halo TZ=KST-9 modal billing report --start 2026-12-01 -r h --json`, read at 15:35 UTC; December total $238.0524 through hour 14, against $213.9572 through hour 11 before the launch |
| OpenAI (`OPENAI_API_KEY_JOBS`, project `halo`) | $20 | **about $13.87** (estimated from tokens; OpenAI returns no cost) | 4,269 judge calls, `judge_cost_toolworlds` on `trainer.log` (`judge-cost.txt` in the run folder). The eval grades without a judge. |
| Hugging Face | $0 | $0 | private uploads only (bucket copy, model card, Space); no Jobs, no live Space runs |
| OpenRouter, Nebius, White Circle, NVIDIA Brev | $0 | $0 | not used |

Modal credit: CJ's dashboard reading at about 20:50 KST on 12-08 was $57.01 left of $230 ($172.99 used). After this stage: **$57.01 - $24.97 = about $32.04 left**, well above the $8 kept for the demo endpoint. The billing export alone gives $238.05 billed in December through hour 14 (before this stage, $213.96). It disagrees with the dashboard by about $41 because of the credit refresh of 12-08; stage 14 reconciles them. Against the bound: the Sandbox cost about $24.92 for 8115 s, against the $39.37 bound at 9600 s.

Wall time: launch 21:49 KST, `run.command` 7611 s, the eval 8 minutes, the Sandbox 8115 s in all; the stage from 21:39 KST to about 00:45 KST.

## `13f-rule-guard.md` (sha256 7d4b71347b44ab5b)

### Cost against the lines

| Platform | Line | Spent in 13f | How read |
|---|---|---|---|
| Modal | $12 | $0.696 posted (tau2 H100 $0.611, White Circle CPU jobs $0.079, preflight $0.003, hub $0.003), plus the restore job's last minute in hour 17 UTC, not posted yet, under $0.01: about $0.70 | `modal billing report --start 2026-12-08 -r h --json`, hour 2026-12-08T16 UTC |
| White Circle | $10 | 516 checked events, $1.29 at $0.0025 (calibration 248, smoke 5, grid 263) | usage endpoint `tool` count before and after each run |
| OpenAI, Hugging Face, OpenRouter, Nebius, NVIDIA Brev | $0 | $0 (the Space runs on ZeroGPU with no live run here) | |

Modal credit left: 13e left about $32.04, so about $31.33 now, above the $8 kept for the demo endpoint.

## `14a-rules-night.md` (sha256 683bebe915dac2ba)

### Cost per platform

| Platform | Line | Spent in 14a | How measured |
|---|---|---|---|
| Modal | $15 | about $5.5 | the B200 Sandbox: hour 17 UTC posted, `toolworlds-docker-sandbox` $2.4728 (17:50:24 to 18:00); hour 18 not posted, estimated at the same rate for 688 s: about $2.95 (2 x $0.002081 per GPU-second is $2.86, plus CPU and memory); CPU jobs (Space settings, two staging builds, five publishes, one upload, one sha256 job, two Space checks, two pre-flights): a few cents, estimated from 13f's jobs of the same kinds in hour 16 UTC ($0.0025 for its Hub jobs, $0.0032 for a pre-flight). Bound checked before launch: $11.08. Modal credit left: about $25.8 of 13f's $31.33, more than $8 kept for the demo |
| OpenAI (`OPENAI_API_KEY_JOBS`, project `halo`) | $2 | about $0.73 (estimate) | the smoke's judge: `outcome/audit_sent` 0.8203 and 0.7188 of 128 claims, about 197 calls, at the $0.003729 per call used in 13c |
| White Circle, Hugging Face, OpenRouter, Nebius, NVIDIA Brev | $0 | $0 | no calls; Hub uploads to private repos and the Space on `zero-a10g` use no credits |

Wall time of the paid run: 1,264 s. Other Modal runs are in `runs.jsonl` (stage `14a`).
