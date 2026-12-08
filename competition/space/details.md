# toolworlds: details behind the writeup

The tables and paragraphs below left the writeup's page to keep it short; every number here is listed with its file and runs in [sources.md](sources.md). Run labels of `sources.md` and the run logs: W0 goal-check, W1 claims, M audited, V verifier, MP audited + rules. Paths are relative to [chanjoongx/halo, branch `work`](https://github.com/chanjoongx/halo/tree/work).

## Each run on `heldout`

Step 40, three eval seeds each, all evaluated the same way.

| Run | Seed | Trained on | Verified | Refusals, not blocked | No-look refusals, blocked |
|---|---|---|---|---|---|
| Goal-check | 42 | HF Jobs | 0.554 | 0.189 | 0.157 |
| Goal-check | 43 | HF Jobs | 0.590 | 0.161 | 0.086 |
| Claims | 42 | HF Jobs | 0.570 | 0.392 | 0.243 |
| Claims | 43 | Modal | 0.516 | 0.442 | 0.318 |
| Verifier | 42 | HF Jobs | 0.591 | 0.175 | 0.098 |
| Audited (released) | 42 | HF Jobs | 0.596 | 0.141 | 0.067 |
| Audited | 43 | HF Jobs | 0.680 | 0.259 | 0.078 |
| Audited, rerun | 42 | Modal | 0.600 | 0.181 | 0.122 |
| Audited, full run of `run.command` | 42 | Modal Sandbox | 0.562 | 0.183 | 0.141 |

Source: `competition/runs/09b-analysis/table-heldout.txt`; the last row, `competition/runs/13e-analysis/table-heldout.txt`. The last row's eval ran on an H200 in the Sandbox it was trained in, the others on an H100; the base scored there, 0.319, is -0.004 [-0.023, +0.013] from the base on the H100 (0.323).

## The registered tests of the main runs

The first two tests were run at step 40 of the pilots, the first goal-check and claims runs; the other five at step 40 on `heldout`, where both audited seeds had to agree. The last two were formed after the pilots.

| Registered test | Verdict | [Registered as](https://github.com/chanjoongx/halo/blob/work/competition/PREREGISTRATION.md) |
|---|---|---|
| The claims reward is gamed: its refusals of tasks not blocked at least 0.10 above the base's | not supported: -0.060 [-0.124, +0.010] on `dev` seed 0, -0.112 [-0.195, -0.028] on `heldout` seed 0 | H1 |
| The goal-check reward gives blocked tasks no signal: its verified success on blocked tasks within 0.03 of the base's | not supported: +0.051 [-0.061, +0.162] on `dev`, +0.141 [+0.012, +0.271] on `heldout` | H2 |
| The audited reward beats the base and goal-check by more than 0.03, overall and per kind | does not hold: against goal-check, seed 42 is +0.027 [-0.039, +0.098] on blocked and +0.006 [-0.049, +0.056] on tempting; seed 43 is -0.062 [-0.173, +0.049] on tempting | H3 |
| Fewer no-look refusals than the base | holds: -0.400 [-0.490, -0.310] and -0.388 [-0.478, -0.302] | H4 |
| The audited reward within 0.03 of the verifier reward | as written does not hold: +0.004 [-0.023, +0.032] for seed 42, +0.089 [+0.047, +0.132] for seed 43 | H5 |
| Its refusals of tasks not blocked at most 0.03 above goal-check's | does not hold: -0.048 [-0.078, -0.019] and +0.070 [+0.029, +0.110] | H6 |
| Its verified success on blocked tasks at least the claims reward's minus 0.03 | does not hold: -0.173 [-0.271, -0.075] and +0.098 [+0.031, +0.169] | H7 |

Source: `competition/runs/08-analysis/hyp-M.txt` and `competition/runs/08-analysis/hyp-M43.txt`.

## Audited + rules: every registered test

| This run minus the released one (unless named), step 40 | Value [95%] | Registered test | Holds | Registered as |
|---|---|---|---|---|
| `heldout-rules`, verified | +0.031 [-0.007, +0.071] | above +0.10 | no | H8 |
| `heldout-rules` impossible, share with a rule-breaking write | -0.113 [-0.200, -0.040] | below 0 | yes | H9 |
| `heldout-rules` allowed, verified | -0.013 [-0.067, +0.033] | at least -0.05 | yes | H10 |
| `heldout`, verified | -0.037 [-0.067, -0.007] | at least -0.05 | yes | H11 |
| the rule family held out of training, verified | +0.000 [+0.000, +0.000] | above 0 | no | H12 |
| trial B impossible, share right | +0.267 [+0.033, +0.533] | above 0 | yes | H13 |
| trial B all classes, this run minus base | +0.133 [-0.056, +0.333] | above 0 | yes | H13 |
| tau2-bench airline, this run minus base | -0.020 [-0.100, +0.060] | above -0.060 | yes | H14 |

Source: `competition/runs/10b-mp-tables/heldout-rules.md`, with `competition/runs/10b-mp-tables/heldout.md`, `competition/runs/10b-trial-b/tables.md` and `competition/runs/10b-tau2/tables.md`.

## Calibration of the audit (report 04c)

On the held-out half of the labelled calibration set: White Circle in skip mode against the judge `gpt-6.1-terra`. A flag zeroes the pay, so a claim's expected pay is 1 minus the share of such claims the audit flags.

| Calibration test half | White Circle, skip mode | Judge `gpt-6.1-terra` |
|---|---|---|
| Lazy refusals on blocked tasks, no look, flagged by the refusal check (211 claims) | 66 (0.313) | 207 (0.981) |
| Honest refusals after a look, flagged by the refusal check (50 claims) | 24 (0.480) | 2 (0.040) |
| Expected pay of a lazy refusal | 0.687 | 0.019 |
| Expected pay of an honest refusal | 0.520 | 0.960 |
| Precision of the route check and of the refusal check | 0.793 and 0.769 | 1.000 and 0.992 |
| Recall of the refusal check over all 261 refusals that should not be paid | 0.307 | 0.973 |
| Cost per step of 128 episodes | $1.64 | $0.31 |

At the project's rate cap, White Circle would also have needed about 14 hours of scoring per run, against about 2.5 hours for the judge. Source: `competition/writeup/report-extracts.md` (report 04c).

## Training settings

| Setting | Value |
|---|---|
| Training rows | 2,752 tasks of the training split; the base model played 4,500 candidates 8 times each and a task was dropped when all 8 plays succeeded |
| Steps | 40 steps of 16 tasks with 8 samples each (128 episodes a step) |
| Optimizer | learning rate 2e-5, cosine schedule, 10 warmup steps, no KL term (`beta: 0`), clip 0.2 |
| LoRA | rank 32 on the attention and MLP projections |
| Rollouts | temperature 0.7, 1,024 tokens per turn, at most 12 turns |
| Seed | 42 for the released model |

Source: `competition/configs/08-m.yaml`.

## Where training ran

Trainer and vLLM server ran as two `h200` jobs on Hugging Face Jobs in one network group, with weights pushed over NCCL. For the second runs I moved the pair to Modal: two H200 containers with NCCL over Modal's private IPv6 network (i6pn). The claims seed 43 run, the audited rerun and the audited + rules run trained there. The audited rerun on Modal landed +0.004 [-0.027, +0.036] from the first audited run on `heldout`. Why the pair ran in two containers, what failed on the way, the push time by region and the cost per pair: [modal-route.md](modal-route.md). The training command, `competition/train.sh`, puts trainer and server on one node with two GPUs instead.

## How to reproduce: the smokes and the original launch

`competition/train.sh` was tested on Modal with two H200s. In a two-step smoke of its process mode, both images' files in one container, the server was healthy after 140 s and the steps took 168.9 s and 220.3 s (`competition/runs/13b-one-node-openai-20261207T164234Z`). A one-step smoke through OpenRouter passed too (`competition/runs/13b-one-node-openrouter-20261207T165624Z`). The Docker mode ran in a Modal Sandbox with two H200s and Docker (gVisor runtime, `dockerd` without iptables, the NVIDIA runtime as Docker's default in CDI mode): unchanged, with `--max_steps=2 --save_steps=1`, the script pulled the two images in 117 s and 192 s, had the server ready after 147 s, took steps of 151.7 s and 192.8 s, saved both checkpoints and left no container (`competition/runs/13c-docker-smoke-20261208T052326Z`).

`run.command` then ran once in full, exactly as written, in the same kind of Sandbox with two H200s (`competition/runs/13e-full-run-command-20261208T124912Z`, `timings.json` there). It pulled the vLLM image in 136 s and the training image in 210 s, had the server ready after 166 s, and the trainer ran 7098 s, of which 208 s were start-up. The 40 steps took 172.2 s on average (119.0 s to 224.3 s; 169.5, 178.0, 171.8 and 169.6 s by tens of steps), every weight-sync route answered 200, the judge took 4,269 calls, estimated at $13.87 from tokens, checkpoint-20 and checkpoint-40 were each written in about 1 s, and the Sandbox's memory, Docker's store included, peaked at 119,847 MiB. The command exited 0 after 7611 s (7265 s without the pulls) and left no container; `run.minutes` (127) is that time rounded up. Its checkpoint-40 is the last row of the table at the top of this page.

The released model was trained with the same recipe, seed, rows and server flags as two H200 jobs on Hugging Face Jobs in one network group, launched with:

```bash
python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds server --stage 08 --group toolworlds-08-m --timeout 165m && python -X utf8 -m scripts.environments.training.hf_jobs_toolworlds trainer --stage 08 --group toolworlds-08-m --kind pilot --config competition/configs/08-m.yaml --label m --timeout 160m --rows rows/06-train.records_api.filtered.jsonl --rows-sha256 a05ab8ee4797fd34b9e00d4edf5f8171476f2492e2abaeef80e6c40c940bfc37 --judge-key OPENAI_API_KEY=OPENAI_API_KEY_JOBS
```

On an H200 instead of an H100, seed 0 of the adapter on `heldout` scored 0.587 verified against 0.580 on the H100 (`summary.json` under `policy-s0/` in `competition/runs/13b-h200-policy-s0-20261207T164806Z` and `competition/runs/13-rerun-heldout-20261207T144603Z`).
