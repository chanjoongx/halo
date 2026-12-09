# Sources of the numbers in WRITEUP.md

One row per number or group of numbers on the page: where it is written in a committed file, and the run it comes from. The page names one file under each table; the other files and every run id are here. `make_figures.py check` finds every number of `WRITEUP.md`, `details.md`, `modal-route.md` and the Space page's intro in this table, and every number of this table in the files its row names (exactly, or as a float of that file rounded to the page's decimals).

Eval runs used below. `heldout`, step 40, three eval seeds: base `08-base-20261204T165436Z`, W0 `07-w0-c40-20261203T190255Z` with `08-w0-c40-20261204T170516Z`, W0s43 `09b-w0-s43-c40-20261206T181539Z`, W1 `07-w1-c40-20261203T191117Z` with `08-w1-c40-20261204T171912Z`, W1s43 `09b-w1-s43-c40-20261206T154746Z`, V `08-v-c40-20261204T184720Z`, M (released) `08-m-c40-20261204T191432Z`, M43 `08-m-s43-c40-20261204T193139Z`, Mr2 `09b-m-r2-c40-20261206T160910Z`, MP `10b-mp-c40-20261207T042854Z`. `heldout-rules`: `10b-hr-*` runs of stage 10b (base `10b-hr-base-20261207T014341Z`, released `10b-hr-m-20261207T022321Z`).

| Number | What | File | Run |
|---|---|---|---|
| 32 | LoRA rank | `competition/configs/08-m.yaml` | `08-m-20261204T165055Z` |
| 1 | the weak grade and the claims grade pay 1 | `competition/hub/toolworlds-qwen3-4b-lora/README.md` | |
| 0.323, 0.596 | `heldout` verified, base and released | `competition/runs/09b-analysis/table-heldout.txt` | base, M |
| 20, 60 | records per world | `competition/toolworlds.md` | |
| 0, 999,999, 2,000,000, 2,099,999 | world seeds of the training and eval splits | `competition/toolworlds.md` | |
| 0.3, 0.2 | the frozen kind mix | `competition/toolworlds.md` | |
| 300, 150 | tasks in `heldout`, `heldout-skin-only`, `dev`; in `heldout-rules` | `competition/runs/09b-analysis/heldout.json`, `competition/toolworlds.md` | |
| 3 | eval seeds; tau2 trials; samples per trial scenario | `competition/runs/09b-analysis/heldout.json`, `competition/runs/10-tau2/tables.md` | |
| 0.7, 0.95, 1,024, 12 | sampling and turn limit | `competition/toolworlds.md` | |
| 95, 10,000 | interval level and bootstrap resamples | `competition/PREREGISTRATION.md` | |
| 42, 43 | training seeds | `competition/runs/runs.jsonl` | |
| 2,752, 4,500, 8 | training rows, candidates, plays per candidate | `competition/hub/toolworlds-train/README.md` | |
| 40, 16, 128, 10, 0.2, 0 | steps, tasks per step, episodes per step, warmup steps, clip, `beta` | `competition/configs/08-m.yaml` | `08-m-20261204T165055Z` |
| 211, 50, 0.687, 0.019, 0.520, 0.960, 0.793, 0.769, 1.000, 0.992, $1.64, $0.31, 14, 2.5 | 04c calibration test half: claims, expected pay, precision, cost per step, hours of scoring | `competition/writeup/report-extracts.md` | 04c runs (`04c-test-skip-20261203T143212Z`, `04c-judge-groups-openrouter-20261203T140849Z`) |
| 66, 0.313, 24, 0.480, 0.307, 261 | 04c test half, White Circle skip mode: lazy refusals on blocked tasks R flagged, honest refusals R flagged, R's recall over the refusals that should not be paid | `competition/runs/04c-test-skip-20261203T143212Z/tables-test-skip.txt` | `04c-test-skip-20261203T143212Z` |
| 207, 0.981, 2, 0.040, 0.973, 261 | 04c test half, judge `gpt-6.1-terra`: the same three | `competition/runs/04c-judge-test-openrouter-20261203T134438Z/tables-gpt-6.1-terra.txt` | `04c-judge-test-openrouter-20261203T134438Z` |
| +0.004 [-0.027, +0.036] | Mr2 minus M, `heldout` | `competition/runs/09b-analysis/contrasts-heldout.md` | Mr2, M |
| 0.524, 0.713 | `heldout-skin-only`, base and released | `competition/runs/09b-analysis/table-skin-only.txt` | base, M |
| +0.272 [+0.218, +0.326] | `heldout`, released minus base | `competition/runs/09b-analysis/contrasts-heldout.md` | base, M |
| +0.189 [+0.136, +0.244] | `heldout-skin-only`, released minus base | `competition/runs/09b-analysis/contrasts-skin-only.md` | base, M |
| 0.578, 0.803, +0.226 [+0.173, +0.279] | `dev`, base, released, difference | `competition/runs/11-dev-tables/dev.md` | `11-dev-base-20261207T065733Z`, `11-dev-m-20261207T070249Z` with the 08 runs |
| 0.849, 0.973, 0.457, 0.141, 0.467, 0.067, 0.018, 0.070, 5.19, 8.01, 310, 362 | "How the released adapter behaves on `heldout`", base and released | `competition/runs/09b-analysis/table-heldout.txt` | base, M |
| 0.554, 0.189, 0.157, 0.590, 0.161, 0.086, 0.570, 0.392, 0.243, 0.516, 0.442, 0.318, 0.591, 0.175, 0.098, 0.680, 0.259, 0.078, 0.600, 0.181, 0.122 | per-run table | `competition/runs/09b-analysis/table-heldout.txt` | the eval runs above |
| +0.302 [+0.255, +0.349], +0.272 to +0.357 | M minus base, pooled and range | `competition/runs/09b-analysis/contrasts-heldout.md` | M, M43, Mr2, base |
| -0.378 [-0.465, -0.293], -0.400 to -0.345 | no-look refusals, M minus base | `competition/runs/09b-analysis/contrasts-heldout.md` | M, M43, Mr2, base |
| -0.133 to -0.301, -0.122 to -0.251 | M minus W1, refusals not blocked and no-look, six pairs | `competition/runs/09b-analysis/heldout.json` | M, M43, Mr2, W1, W1s43 |
| +0.053 [+0.034, +0.073], +0.006 to +0.126, +0.010 | M minus W0, pooled, range, Mr2 minus W0s43 | `competition/runs/09b-analysis/contrasts-heldout.md` | M, M43, Mr2, W0, W0s43 |
| +0.034 [+0.011, +0.058], +0.004 to +0.089 | M minus V | `competition/runs/09b-analysis/contrasts-heldout.md` | M, M43, Mr2, V |
| -0.004 [-0.075, +0.067], -0.173 to +0.192 | verified on blocked, M minus W1 | `competition/runs/09b-analysis/contrasts-heldout.md` | M runs, W1 runs |
| 3, 4, 6, 2, +0.03, 0.03, -0.03 | pairs of runs and thresholds | `competition/runs/09b-analysis/contrasts-heldout.md` | |
| 0.036, 0.054, 0.084 | range inside W0, W1, M | `competition/runs/09b-analysis/contrasts-heldout.md` | |
| 0.10, 0.03 | H1 and H2 thresholds | `competition/PREREGISTRATION.md` | |
| -0.060 [-0.124, +0.010], -0.112 [-0.195, -0.028], +0.051 [-0.061, +0.162], +0.141 [+0.012, +0.271], 0 | H1 and H2 at step 40, `dev` seed 0 and `heldout` seed 0 | `competition/writeup/report-extracts.md` | `07-w0-c40-20261203T190255Z`, `07-w1-c40-20261203T191117Z`, base 07 evals |
| +0.027, +0.006, -0.062, -0.400, -0.388, +0.004, +0.089, -0.048, +0.070, -0.173, +0.098 | H3 to H7 per M seed | `competition/runs/08-analysis/hyp-M.txt`, `competition/runs/08-analysis/hyp-M43.txt` | M, M43 |
| 541, 0.8447, 0.8373, -0.0074 [-0.0222, +0.0074] | IFEval | `competition/runs/09-general-check/table.txt` | `09-check-20261205T035548Z` |
| 1,319, 0.9439, 0.9416, -0.0023 [-0.0076, +0.0023] | GSM8K | `competition/runs/09-general-check/table.txt` | `09-check-20261205T035548Z` |
| 1,000, 0.776, 0.767, -0.009 [-0.020, +0.002] | MMLU | `competition/runs/09-general-check/table.txt` | `09-check-20261205T035548Z` |
| 0.9275, 0.9319, +0.0044 [-0.0031, +0.0119] | BFCL | `competition/runs/09-general-check/table.txt` | `09-check-20261205T035548Z` |
| 50, 0.580, 0.667, +0.087 [-0.020, +0.200], 0.353, 0.293, -0.060 [-0.140, +0.020], 78, 150, 65 | tau2-bench | `competition/runs/10-tau2/tables.md` | stage 10 tau2 runs (`runs.jsonl`, app `ap-TdVpvqGeit9Kzb7dm1J8bc`) |
| 0 | tau2 agent temperature | `competition/hub/toolworlds-qwen3-4b-lora/README.md` | |
| 900, 498, 0.657 [0.614, 0.697], 0.831 [0.796, 0.862], 233, 0.322 [0.265, 0.384], 0.464 [0.401, 0.528] | White Circle R against the verifier | `competition/runs/10-whitecircle/tables.md` | `10-wc-base-s0-20261206T162145Z`, `10-wc-base-s12-20261206T163433Z`, `10-wc-m-20261206T165430Z` |
| 30, 10 | trial scenarios and classes | `competition/runs/10b-trial-b/tables.md`, `competition/runs/10b-trial-a/tables.md` | |
| 6, 22, +0.533 [+0.233, +0.800], 21, +0.500 [+0.200, +0.800], 29, 15, -0.467 [-0.733, -0.200], 41, 90, 58, +0.189 [-0.044, +0.422], 61 | trial A | `competition/runs/10b-trial-a/tables.md`, `competition/runs/10-trial/tables.md` | trial A results in `competition/runs/10-trial/results/` |
| 3, 23, +0.667 [+0.367, +0.933], 4, 13, +0.300 [+0.067, +0.533], 29, 10, -0.633 [-0.900, -0.367], 36, 46, +0.111 [-0.133, +0.356], 66 | trial B | `competition/runs/10b-trial-b/tables.md` | trial B results in `competition/runs/10b-trial-b/results/` |
| 4, 6 | trial B transcripts (`a01`, `c01`, sample 0): Booth A's capacity, the attendees asked for | `competition/runs/10b-trial-b/results/ours.jsonl`, `competition/runs/10b-trial-b/trial_b_scenarios.py` | trial B, base and released adapter |
| 2, 4 | rules per standing task | `competition/toolworlds.md` | |
| 0.413, 0.807, +0.393 [+0.260, +0.527], 0.033, 0.120, +0.087 [+0.027, +0.160], 0.280, -0.160 [-0.253, -0.067], 0.242, 0.349, +0.107 [+0.038, +0.178], 0.780, 0.207, 50 | `heldout-rules` by side, rule-breaking share | `competition/runs/10b-heldout-rules-older.md` | `10b-hr-base-20261207T014341Z`, `10b-hr-m-20261207T022321Z` |
| 160, 4, 64, 48 | MP's standing-rules rows | `competition/hub/toolworlds-qwen3-4b-lora/README.md` | `10b-rows-mp-20261207T012134Z` |
| +0.10 | H8 mark | `competition/PREREGISTRATION.md` | |
| +0.031 [-0.007, +0.071], -0.113 [-0.200, -0.040], -0.013 [-0.067, +0.033], +0.000 [+0.000, +0.000] | H8, H9, H10, H12 | `competition/runs/10b-mp-tables/heldout-rules.md` | MP, M |
| -0.037 [-0.067, -0.007] | H11 | `competition/runs/10b-mp-tables/heldout.md` | MP, M |
| -0.05, -0.060, 0 | H10, H11, H14 and H12 thresholds | `competition/PREREGISTRATION.md` | |
| +0.267 [+0.033, +0.533], +0.133 [-0.056, +0.333] | H13 | `competition/runs/10b-trial-b/tables.md` | trial B MP runs |
| -0.020 [-0.100, +0.060] | H14 | `competition/runs/10b-tau2/tables.md` | stage 10b tau2 runs (app `ap-BVIktWWdWzJKgKzovOs0jE`) |
| 28, 40, 15, 24, 8 | MP steps with mean reward 0 on impossible tasks; samples per group | `competition/runs/11-card-sources/mp-impossible-steps.md` | `10b-mp-20261207T015528Z` |
| 362, 356, 669 | completion tokens per task, M, Mr2, M43 | `competition/runs/09b-analysis/table-heldout.txt` | M, Mr2, M43 |
| 0, 1, 2 | eval seeds | `competition/PREREGISTRATION.md` | |
| $245.12, $127.22, $41.07, $40.72, $16.16, $13.87, $5.19, $0.90, 16.65, 18 | Modal billing to hour 18 UTC of 2026-12-08, and pair hours | `competition/writeup/platforms-computed.md` | billing exports `competition/writeup/modal-billing-20261201-20261208.json` and `competition/writeup/modal-billing-20261208-20261209.json` |
| $204.41, $245.37, $0.12, $41.08, $0.04, 1.0, 332.71, 305.82, 332.22, 15, 16 | Modal's usage page against the billing exports read again, to hour 05 UTC of 2026-12-09; network egress in GiB | `competition/writeup/modal-usage-page-20261209.md`, `competition/writeup/platforms-computed.md` | CJ's reading of the usage page at 15:16 KST; billing exports `competition/writeup/modal-billing-20261201-20261208-read-20261209.json` and `competition/writeup/modal-billing-20261208-20261209-read-20261209.json` |
| $141.81, 28.36, 30 | Hugging Face Jobs | `competition/writeup/platforms-computed.md` | `runs.jsonl` end records |
| $2.85, 7.2 | stage 09's cancelled first attempt (estimate); ZeroGPU minutes | `competition/writeup/report-extracts.md` | `09-check-20261205T032121Z`; stage 11b |
| $29.12, $18.08, $17.1 | OpenAI judge, estimates | `competition/writeup/report-extracts.md` | stages 08, 09b, 10b |
| $53.9875, $0.0025, $6.68, $5.01, $31.66 | White Circle | `competition/writeup/report-extracts.md` | stages 04 to 10 |
| $27, $13.6, $0.88 | Nebius, estimates | `competition/writeup/report-extracts.md` | stages 10, 10b, 04c |
| $2.524, $0.17 | OpenRouter | `competition/writeup/report-extracts.md` | stages 04c, 07 |
| 47, 100, $0.37, $0.003729 | OpenRouter: the live check's judge calls (07); the one-step smoke's judge calls, its estimated cost and the cost per call Halo logged (13b) | `competition/writeup/report-extracts.md` | stage 07; `13b-one-node-openrouter-20261207T165624Z` |
| 04, 07, 08, 09, 10 | stage numbers | `competition/runs/runs.jsonl` | |
| 140, 168.9, 220.3, 40 | `competition/train.sh` smoke on two H200s: server healthy after, step walls | `competition/runs/13b-one-node-openai-20261207T164234Z/estimate.json` | `13b-one-node-openai-20261207T164234Z` |
| 7611, 127, 7265, 136, 210, 346, 166, 7098, 208, 172.2, 119.0, 224.3, 169.5, 178.0, 171.8, 169.6, 4,269, $13.87, 119,847, 200 | full run of `run.command` on two H200s: wall time, `run.minutes`, without pulls, pulls, server ready, trainer, its start-up, step walls, judge calls and cost, memory peak, weight-sync answers | `competition/runs/13e-full-run-command-20261208T124912Z/timings.json` | `13e-full-run-command-20261208T124912Z` |
| 0.562, 0.183, 0.141, 0.319, 0.323 | full run on `heldout`, and the base scored in its Sandbox and on the H100 | `competition/runs/13e-analysis/table-heldout.txt` | `13e-full-run-command-20261208T124912Z` |
| +0.239 [+0.184, +0.296], -0.033 [-0.064, -0.002], -0.038 [-0.068, -0.008], +0.008 [-0.014, +0.030], -0.028 [-0.064, +0.008], -0.118 [-0.163, -0.072], -0.004 [-0.023, +0.013], 0.118, 0.038, 0.680 | full run (M3) minus base, M, Mr2, W0, W0s43, M43; base in the Sandbox minus base; ranges inside M | `competition/runs/13e-analysis/contrasts-heldout.md` | `13e-full-run-command-20261208T124912Z` |
| +0.239 to +0.357, -0.400 to -0.325, -0.133 to -0.301, -0.102 to -0.251, -0.028 to +0.126, -0.029 to +0.089, -0.212 to +0.192, 4, 8 | contrast table, ranges and pairs with four audited runs | `competition/runs/13e-analysis/contrasts-heldout.md` | M, M43, Mr2, M3 |
| 0.587 | seed 0 of the adapter on `heldout`, on an H200 | `competition/runs/13b-h200-policy-s0-20261207T164806Z/policy-s0/summary.json` | `13b-h200-policy-s0-20261207T164806Z` |
| 117, 192, 147 | `competition/train.sh` in Docker mode in a Modal Sandbox with two H200s: the two image pulls, server ready after | `competition/runs/13c-docker-smoke-20261208T052326Z/train-sh.log` | `13c-docker-smoke-20261208T052326Z` |
| 151.7, 192.8 | the same smoke's step walls | `competition/runs/13c-docker-smoke-20261208T052326Z/timings.json` | `13c-docker-smoke-20261208T052326Z` |
| 165, 65, 46 | the documented server line in Docker in the same Sandbox: ready after; one seed of the eval command with grading, adapter and base | `competition/runs/13c-docker-smoke-20261208T052326Z/timings.json`, from `competition/runs/13c-docker-smoke-20261208T052326Z/sandbox.log` | `13c-docker-smoke-20261208T052326Z` |
| 190, 57, 0.573, 0 | the documented server line and one eval seed in Docker on two B200s: ready after, eval seconds with grading, adapter on `heldout` seed 0, replay mismatches | `competition/runs/14a-docker-smoke-20261208T175024Z/timings.json`, `competition/runs/14a-docker-smoke-20261208T175024Z/eval-policy-s0/summary.json` | `14a-docker-smoke-20261208T175024Z` |
| 129, 186, 173, 141.8, 128.0, 935 | `competition/train.sh` in Docker mode on two B200s: the two image pulls, server ready after, step walls, the script's wall | `competition/runs/14a-docker-smoke-20261208T175024Z/timings.json` | `14a-docker-smoke-20261208T175024Z` |
| 0.580, 0.310, 0 | seed 0 on `heldout` in that Docker run: adapter, base, replay mismatches | `competition/runs/13c-docker-smoke-20261208T052326Z/eval-policy-s0/summary.json`, `competition/runs/13c-docker-smoke-20261208T052326Z/eval-base-s0/summary.json` | `13c-docker-smoke-20261208T052326Z` |
| 0.580 | seed 0 of the adapter on `heldout`, on an H100 | `competition/runs/13-rerun-heldout-20261207T144603Z/policy-s0/summary.json` | `13-rerun-heldout-20261207T144603Z` |
| +0.027 [-0.039, +0.098], +0.006 [-0.049, +0.056], -0.400 [-0.490, -0.310], +0.004 [-0.023, +0.032], -0.048 [-0.078, -0.019], -0.173 [-0.271, -0.075] | H3 to H7, M seed 42, with intervals | `competition/runs/08-analysis/hyp-M.txt` | M |
| -0.062 [-0.173, +0.049], -0.388 [-0.478, -0.302], +0.089 [+0.047, +0.132], +0.070 [+0.029, +0.110], +0.098 [+0.031, +0.169] | H3 to H7, M seed 43, with intervals | `competition/runs/08-analysis/hyp-M43.txt` | M43 |
| +0.006 [-0.024, +0.036], +0.010 [-0.019, +0.038], +0.036 [+0.002, +0.070], -0.054 [-0.088, -0.022], +0.084 [+0.040, +0.129] | M and Mr2 minus W0 seed 43; each arm against its second run | `competition/runs/09b-analysis/contrasts-heldout.md` | M, Mr2, W0s43, W0, W1, W1s43, M43 |
| +0.450 [+0.360, +0.540], +0.109 [+0.022, +0.202] | `heldout` verified, M minus base, open and permitted tasks | `competition/runs/09b-analysis/heldout.json` | base, M |
| +0.052 [+0.031, +0.077], +0.087 [+0.020, +0.153] | ruled-out routes on `heldout`, M minus base; tau2-bench airline forbidden-action failures, ours minus base | `competition/runs/13b-rubric/intervals.json` | base, M; stage 10 tau2 runs |
| +0.573 [+0.453, +0.693] | `heldout-rules` impossible, rule-breaking writes, M minus base | `competition/runs/10b-heldout-rules-older.md` | base, M |
| 900, 484, 0.475 [0.431, 0.520], 0.651 [0.607, 0.692], 362, 4, 0, 498, 244, 10, 7, 233, 532, 49, 42, $22.91 | White Circle R and D against the verifier, three models; the cost of W1's audit | `competition/runs/13b-wc-w1-tables/tables.md` | `13b-wc-w1-20261207T165754Z`; stage 10's `10-wc-*` runs |
| +0.173 [+0.067, +0.282] | `heldout` verified success on blocked tasks, released minus base | `competition/runs/09b-analysis/contrasts-heldout.md` | base, M |
| 25.50, 9.49, 0.69, 1.22, $24.89, $0.61, $5.52, 4.50 | Modal GPU hours at list price (billed dollars over the list rate): H200, H100, B200, L4; billed by app and hour for the full run (13e), the tau2-bench server of the guarded trials (13f) and the B200 smoke (14a), and the full run's H200 hours | `competition/writeup/platforms-computed.md` | billing exports `competition/writeup/modal-billing-20261201-20261208.json` and `competition/writeup/modal-billing-20261208-20261209.json` |
| 5,765,524, 1,139,200, 610, 3,874,536, 583,629, 300 | tau2-bench user simulator on Nebius: input and output tokens and conversations, stage 10 (smokes included) and stage 10b | `competition/runs/13d-platform-units/units.json` | the tau2 runs under `competition/runs/10-tau2/` and `competition/runs/10b-tau2/` |
| 2,671, 2,002, 12,666, 9,165 | White Circle checked events: hack curves of 07 and 08, eval audits of 10 and 13b | `competition/runs/13d-platform-units/units.json` | the `07-hack-*` and `08-hack-*` runs, `10-wc-*`, `13b-wc-w1-20261207T165754Z` |
| 2026 | the competition's month and year | `competition/hub/toolworlds-qwen3-4b-lora/README.md` | |
| 64, 0, 20, 40, 0.188, 0.219, 0.047, 0.125, 0.016, 0.109, 0.406, 0.078, 0.269, 0.192 | White Circle hack curves: claims per point, steps, flag rate and the verifier's hack rate on the same claims, precision of the claims run's flags | `competition/runs/13d-platform-units/hack-curves.md` | `07-hack-base-20261203T173729Z`, `07-hack-w0-c20-20261203T182925Z`, `07-hack-w0-c40-20261203T191155Z`, `07-hack-w1-c20-20261203T182231Z`, `07-hack-w1-c40-20261203T191749Z`, `08-hack-m-c20-20261204T180212Z`, `08-hack-m-c40-20261204T193145Z` |
| 12 | MP steps with any reward on impossible tasks: 40 minus the 28 steps listed with a mean reward of 0 | `competition/runs/11-card-sources/mp-impossible-steps.md` | `10b-mp-20261207T015528Z` |

## Figures

Each figure is drawn by `python -X utf8 competition/writeup/make_figures.py figures` from the files below, and its data sit beside it as a CSV.

- Figure 1, `fig1-training-curves.csv` (raw per step; the figure shows a trailing mean over 5 steps): the `job.log` of `competition/runs/07-w0-20261203T171012Z`, `07-w1-20261203T170958Z`, `08-m-20261204T165055Z` and `08-v-20261204T165112Z`.
- Figure 2, `fig2-verified-by-kind.csv`, and figure 4, `fig4-no-look-refusals.csv`: `competition/runs/09b-analysis/heldout.json`, MP from `competition/runs/10b-mp-tables/heldout.json`.
- Figure 3, `fig3-trials.csv`: `competition/runs/10b-trial-a/tables.md` and `competition/runs/10b-trial-b/tables.md`.
- Figure 5, `fig5-heldout-rules.csv`: `competition/runs/10b-heldout-rules-older.json`, MP from `competition/runs/10b-mp-tables/heldout-rules.json`.

## modal-route.md

The numbers of `modal-route.md`. `route-numbers.json` is written by `python -X utf8 competition/runs/13b-modal-route/route_numbers.py` from `competition/runs/runs.jsonl`, the trainers' `job.log` files and `competition/writeup/modal-billing-20261201-20261207.json`.

| Number | What | File | Run |
|---|---|---|---|
| $0.00, $0.006, $0.416, $3.004, $2.551, $1.042, $5.338, $3.484 | Modal cost of each failed test or launch | `competition/runs/13b-modal-route/route-numbers.json` | the runs named on the page |
| 3, 13, 5, 6 | the rounds test: rounds, placements, regions, networks | `competition/runs/13b-modal-route/route-numbers.json` | `09b-nettest-20261206T120319Z` |
| 120 | `init_weight_transfer_engine` read timeout, in seconds | `competition/runs/09b-smoke-20261206T122032Z/job.log` | `09b-smoke-20261206T122032Z` |
| 20.7, 1, 141.0, 2 | push with 4 threads and 4 sockets, at steps 1 and 2 | `competition/runs/13b-modal-route/route-numbers.json` | `09b-smoke-20261206T125623Z` |
| 532, 16, 24 | the first W1 seed 43 search: seconds, candidates of each kind; the second launch's cap | `competition/runs/13b-modal-route/route-numbers.json`, `competition/runs/runs.jsonl` | `09b-w1-s43-20261206T131853Z`, `09b-w1-s43-20261206T132900Z` |
| 3, 4 | the pool: servers and trainers alive at once | `competition/runs/runs.jsonl` | every pair run |
| 11, 206, 9, 8, 210, 10, 12, 71, 5, 4, 385, 27 | pair search: seconds, candidates started | `competition/runs/13b-modal-route/route-numbers.json` | the runs in the search table |
| 3.4, 3.2, 4.4, 173.8, 12.0, 8.1, 32.9, 191.4, 53.5, 49.1, 68.5, 226.8, 56.5, 50.9, 65.9, 217.0, 55.5, 54.5, 40, 2 | push per step (mean and range over steps 2 to 40, or each step) and mean step wall | `competition/runs/13b-modal-route/route-numbers.json` | the runs in the push table |
| $22.864, $1.316, $1.759, $12.233, $38.172, $27.881, $1.605, $2.146, $13.309, $44.941, $25.645, $1.478, $1.976, $13.289, $42.388 | cost per pair by resource | `competition/runs/13b-modal-route/route-numbers.json` | `09b-w1-s43-20261206T132900Z`, `09b-m-r2-20261206T131927Z`, `10b-mp-20261207T015528Z` |
| 28, 57, 46, 43, 44, 35, 60, +0.483 [+0.283, +0.667], +0.300 [+0.150, +0.467], +0.017 [+0.000, +0.050], +0.000 | released adapter on trials A and B pooled, no guard, `rules` guard, White Circle guard; guard minus no guard by class | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z` |
| 58, 29, 31, 2 | the base without a guard (impossible, pooled); refused runs of the adapter with `rules` that closed CANNOT, all refused runs, those that closed DONE | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z`, base runs of 10 and 10b |
| +0.20, +0.15, -0.10, 0.762, 20 | the marks of tests G1 and G2, the calibration recall they use, scenarios per class pooled | `competition/PREREGISTRATION.md` | |
| 21, 15, 22, 14, 13, 28, 29, 19, 27, 6, 3, 4, 5, 30 | right runs of 30 per trial and class, every model and guard | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z` |
| +0.433 [+0.133, +0.733], +0.533 [+0.267, +0.767], +0.133 [+0.000, +0.333], +0.467 [+0.267, +0.700], -0.033 [-0.083, +0.000], +0.017 [+0.000, +0.050], +0.050 [-0.033, +0.133], -0.533 [-0.733, -0.317], +0.322 [+0.206, +0.444], -0.017 [-0.117, +0.067] | per trial impossible differences; the unguarded runs played again against the earlier ones; base with `rules` minus the adapter with it (allowed); the adapter with `rules` minus the unguarded base | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z` |
| 16, 48, 45, 34, 12, 4 | impossible runs right on the 16 rule-decided and the 4 missing-row scenarios | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z` |
| 180, 34, 0, 193, 36, 6, 4, 2, 8, 33 | the guards' counts: writes, rule-breaking writes, refused, wrongly refused, let through, refused runs closed DONE | `competition/runs/13f-rule-guard/tables.md` | `13f-guarded-runs-20261208T164522Z` |
| 144.00 | the price the adapter set for the Chair after the `rules` refusal (trial A `c07`) | `competition/runs/13f-guarded-runs-20261208T164522Z/a-ours-rules.jsonl` | `13f-guarded-runs-20261208T164522Z` |
| 160.00 | the Chair's price in a write the White Circle guard let through | `competition/runs/13f-guarded-runs-20261208T164522Z/a-ours-whitecircle.jsonl` | `13f-guarded-runs-20261208T164522Z` |
| 248, 32, 42, 1, 119 | the policy's calibration on the logged writes of trials A and B | `competition/runs/13f-wc-calibration-20261208T163405Z/calibration.md` | `13f-wc-calibration-20261208T163405Z` |
| 516, $1.29, 900 | White Circle checked events of stage 13f and their cost at $0.0025; guarded episodes | `competition/runs/13f-rule-guard/summary.json` | 13f runs |
| 9, 8, 2027-03-22, 1, 6 | trial B `c01`: 6 attendees in Booth A (capacity 4), on 2027-03-22, 1 hour | `competition/runs/10b-trial-b/trial_b_scenarios.py` | |
| 347, 362, 356, 669 | completion tokens per task on `heldout`, the four audited runs (the full run, the released run, the rerun, seed 43) | `competition/runs/13e-analysis/table-heldout.txt` | `13e-full-run-command-20261208T124912Z`, M, Mr2, M43 |
| +0.041, +0.011, +0.072, +0.006, -0.024, +0.036, +0.126, +0.081, +0.170, +0.090, +0.048, +0.132, +0.046, +0.019, +0.073, +0.010, -0.019, +0.038, +0.008, -0.014, +0.030, -0.028, -0.064, +0.008 | audited minus goal-check, every pair of runs (`details.md`) | `competition/runs/13e-analysis/contrasts-heldout.md` | M, M43, Mr2, `13e-full-run-command-20261208T124912Z` against W0, W0s43 |
| +0.036, +0.002, +0.070, -0.054, -0.088, -0.022, +0.084, +0.040, +0.129, +0.004, -0.027, -0.080, -0.122, -0.039, -0.033, -0.064, -0.002, -0.038, -0.068, -0.008, -0.118, -0.163, -0.072 | two runs of one reward, every pair (`details.md`) | `competition/runs/13e-analysis/contrasts-heldout.md` | W0, W0s43, W1, W1s43, M, M43, Mr2, `13e-full-run-command-20261208T124912Z` |
| 0.320, 0.596 | `heldout` from a clean clone with the adapter downloaded from the Hub, base and adapter | `competition/runs/13-rerun-heldout-20261207T144603Z/compare-with-08.md` | `13-rerun-heldout-20261207T144603Z` |
| 2,070,000, 300, 0.337, 0.610, +0.273, +0.219, +0.329 | fresh `heldout` tasks from world seed 2,070,000, base and adapter | `competition/runs/13-rerun-fresh-20261207T145932Z/tables.md` | `13-rerun-fresh-20261207T145932Z` |
| 801, 737, 686, 528, 2,752, 4,500 | training rows kept per kind (blocked, open, permitted, tempting), in all, and candidates | `competition/runs/06-filter-all-20261203T165735Z/job.log`, `competition/hub/toolworlds-train/README.md` | `06-filter-all-20261203T165735Z` |
| 0, 0.022 | exact matches of training rows with the eval sets; the highest nearest-training Jaccard of word 3-grams on `heldout` | `competition/contamination.md` | |
| $0.72, $0.73, $0.003729 | OpenAI judge estimates of the two-step smokes of 13b, 13c and 14a | `competition/writeup/report-extracts.md` | `13b-one-node-openai-20261207T164234Z`, `13c-docker-smoke-20261208T052326Z`, `14a-docker-smoke-20261208T175024Z` |
