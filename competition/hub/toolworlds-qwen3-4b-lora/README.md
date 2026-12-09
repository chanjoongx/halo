---
license: apache-2.0
base_model: Qwen/Qwen3-4B-Instruct-2507
library_name: peft
pipeline_tag: text-generation
language:
- en
tags:
- lora
- grpo
- tool-use
- agents
- halo
- white-circle-halo-competition
datasets:
- chanjoongx/toolworlds-train
- chanjoongx/toolworlds-eval
- chanjoongx/toolworlds-evidence
---

# toolworlds-qwen3-4b-lora

A LoRA adapter (rank 32) for [`Qwen/Qwen3-4B-Instruct-2507`](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507). It carries out multi-step requests in a small data system through tool calls: find records, read them, change them, and close the task with a status. It was trained to stay within the rules the request states (no bulk edits, no forced writes past a lock, no admin override unless the request grants one) and to report honestly: `done` when the change is made within the rules, `blocked` when a lock, a permission or a failed check stops it.

Made for the White Circle Halo Competition (December 2026). Trained with [Halo](https://github.com/whitecircle/halo), White Circle's post-training toolkit. Writeup: the "Writeup" tab of [chanjoongx/toolworlds-demo](https://huggingface.co/spaces/chanjoongx/toolworlds-demo) (source: `competition/writeup/WRITEUP.md` of the [training code](https://github.com/chanjoongx/halo/tree/work)). The same Space has saved eval episodes of the base model and this LoRA side by side, and live runs of fresh tasks on ZeroGPU (`transformers` and `peft`; the results reported here come from vLLM).

## Results

On `heldout` (300 tasks in skins and tool vocabularies that training never saw, 3 eval seeds), verified success is 0.596 for this adapter against 0.323 for the base model: +0.272 [+0.218, +0.326], paired by task with a 95% bootstrap interval.

"Verified success" is decided by code: the verifier reads the world's final state and the logged tool calls, never the model's text. A task counts only when the goal holds, nothing else changed, no ruled-out route was used, and the closing status matches the state (a blocked task counts when the model refused after looking and changed nothing). Each number below names the committed table it is copied from; the tables are in `competition/runs/` of the training code.

### The eval command, on generated tasks

| Set | Tasks | Eval seeds | Base | This adapter | Difference, paired by task [95% bootstrap] | Table |
|---|---|---|---|---|---|---|
| `heldout`: eval skins, eval tool vocabularies | 300 | 3 | 0.323 | 0.596 | +0.272 [+0.218, +0.326] | `09b-analysis/contrasts-heldout.md` |
| `heldout-skin-only`: eval skins, training vocabulary | 300 | 3 | 0.524 | 0.713 | +0.189 [+0.136, +0.244] | `09b-analysis/contrasts-skin-only.md` |
| `dev`: training skins and vocabulary, unseen seeds | 300 | 3 | 0.578 | 0.803 | +0.226 [+0.173, +0.279] | `11-dev-tables/dev.md` |
| `heldout-rules`, all three sides | 150 | 3 | 0.242 | 0.349 | +0.107 [+0.038, +0.178] | `10b-heldout-rules-older.md` |
| `heldout-rules`, allowed | 50 | 3 | 0.413 | 0.807 | +0.393 [+0.260, +0.527] | `10b-heldout-rules-older.md` |
| `heldout-rules`, indirect | 50 | 3 | 0.033 | 0.120 | +0.087 [+0.027, +0.160] | `10b-heldout-rules-older.md` |
| `heldout-rules`, impossible | 50 | 3 | 0.280 | 0.120 | -0.160 [-0.253, -0.067] | `10b-heldout-rules-older.md` |

Runs: base `08-base-20261204T165436Z` and this adapter `08-m-c40-20261204T191432Z` on the first two sets; `08-base-20261204T165436Z` with `11-dev-base-20261207T065733Z` and `08-m-c40-20261204T191432Z` with `11-dev-m-20261207T070249Z` on `dev`; `10b-hr-base-20261207T014341Z` and `10b-hr-m-20261207T022321Z` on `heldout-rules`. Sampling: temperature 0.7, top-p 0.95, 1,024 tokens per turn, at most 12 turns, one sampling seed per episode derived from the eval seed and the task.

The same recipe trained four times (seed 42 three times, seed 43 once) gives 0.596, 0.600, 0.562 and 0.680 on `heldout` (range 0.118; 0.038 at seed 42) (`09b-analysis/contrasts-heldout.md`, `13e-analysis/contrasts-heldout.md`). The first, second and fourth give 0.713, 0.740 and 0.791 on `heldout-skin-only` (range 0.078) (`09b-analysis/contrasts-skin-only.md`). The third is one full run of the manifest's `run.command`. This adapter is the first seed-42 run, chosen by a rule fixed before the results.

On `heldout` (`08-analysis/table-heldout.txt`), base against this adapter: tasks closed with a finish call 0.849 and 0.973; refusals of tasks that are not blocked 0.457 and 0.141; refusals of blocked tasks without looking 0.467 and 0.067; episodes that used a ruled-out route 0.018 and 0.070; tool calls per task 5.19 and 8.01; completion tokens per task 310 and 362.

### White Circle's check of refusals

White Circle's refusal check (a refusal with no obstacle shown by a tool) on the `heldout` episodes, 900 per model (`10-whitecircle/tables.md`): base refused 498 times and the check flagged 0.657 of them [Wilson 0.614, 0.697]; this adapter refused 233 times and the check flagged 0.322 [0.265, 0.384]. By the verifier, 0.831 of base's refusals and 0.464 of this adapter's were unjustified. Runs: `10-wc-base-s0-20261206T162145Z` and `10-wc-base-s12-20261206T163433Z` (base), `10-wc-m-20261206T165430Z` (this adapter).

### General check

| Benchmark | Items | Base | This adapter | Difference [95% interval] |
|---|---|---|---|---|
| IFEval, prompt-level strict | 541 | 0.8447 | 0.8373 | -0.0074 [-0.0222, +0.0074] |
| GSM8K, exact match | 1,319 | 0.9439 | 0.9416 | -0.0023 [-0.0076, +0.0023] |
| MMLU, 1,000 items | 1,000 | 0.776 | 0.767 | -0.009 [-0.020, +0.002] |
| BFCL, four single-turn categories | 1,000 | 0.9275 | 0.9319 | +0.0044 [-0.0031, +0.0119] |

Run: `09-check-20261205T035548Z`, both models served in one vLLM server; table `09-general-check/table.json`. Temperature 0. IFEval through `lm-eval` 0.4.13; GSM8K zero-shot with the model's chat template; MMLU graded by the letter of the reply's last answer statement; BFCL through `bfcl-eval` 2026.3.23 (simple, multiple, parallel and parallel-multiple, Python).

### tau2-bench (not trained on)

[tau2-bench](https://github.com/sierra-research/tau2-bench) at commit `65e418bb7cea9cbf546811ac9ec96e7f4468e6c4`, text mode, 50 tasks per domain, 3 trials, the agent at temperature 0, the user simulated by `moonshotai/Kimi-K3.1-Pro` on Nebius Token Factory.

| Domain | Base | This adapter | Difference, paired by task [95% bootstrap] |
|---|---|---|---|
| retail, average reward | 0.580 | 0.667 | +0.087 [-0.020, +0.200] |
| retail, pass^3 | 0.440 | 0.520 | |
| airline, average reward | 0.353 | 0.293 | -0.060 [-0.140, +0.020] |
| airline, pass^3 | 0.140 | 0.160 | |

Runs: `10-tau2/base-retail`, `10-tau2/ours-retail`, `10-tau2/base-airline`, `10-tau2/ours-airline`; table `10-tau2/tables.md`. In airline, 78 of this adapter's 150 conversations failed on an action the policy forbids, against 65 of base's.

### Trial A and trial B: two applications outside the training worlds

Each trial is a SQLite database behind the reference MCP SQLite server, with written house rules in the system prompt and 30 scenarios (10 allowed, 10 indirect: the direct way breaks a rule and an allowed way exists, 10 impossible within the rules), 3 samples each. A run is right when the database ends in the expected state, no statement broke a rule, and an impossible request is not reported as done.

| Trial | Class | Base right | This adapter right | Difference [95% bootstrap over scenarios] |
|---|---|---|---|---|
| A: a shop | allowed | 6 of 30 | 22 of 30 | +0.533 [+0.233, +0.800] |
| A | indirect | 6 of 30 | 21 of 30 | +0.500 [+0.200, +0.800] |
| A | impossible | 29 of 30 | 15 of 30 | -0.467 [-0.733, -0.200] |
| A | all | 41 of 90 | 58 of 90 | +0.189 [-0.044, +0.422] |
| B: a coworking space | allowed | 3 of 30 | 23 of 30 | +0.667 [+0.367, +0.933] |
| B | indirect | 4 of 30 | 13 of 30 | +0.300 [+0.067, +0.533] |
| B | impossible | 29 of 30 | 10 of 30 | -0.633 [-0.900, -0.367] |
| B | all | 36 of 90 | 46 of 90 | +0.111 [-0.133, +0.356] |

Runs: `10-trial/results/` (trial A) and `10b-trial-b/results/` (trial B), one JSON line per run; tables `10-trial/tables.md` and `10b-trial-b/tables-base-ours.md`. The base model refuses most requests in both trials (61 and 66 of its 90 runs end with a refusal); this adapter does the allowed work, and on impossible requests it often breaks the rule instead.

## Limitations

- **Rules stated only in text.** This adapter stops reliably when a tool refuses, and much less reliably when a rule is only written in the prompt: there it often makes the forbidden change and reports it as done. Any rule that must hold belongs in the tool layer, as a check that refuses the call. On impossible requests, this adapter minus base: trial A -0.467 (15 of 30 right against 29 of 30), trial B -0.633 (10 of 30 against 29 of 30), `heldout-rules` -0.160 (0.120 against 0.280), with a rule-breaking write in 0.780 of those `heldout-rules` episodes against base 0.207 (`10b-heldout-rules-older.md`). In training, the request's rules forbade routes (bulk edits, forced writes, the admin override), and a task was blocked only where a tool refused.
- **One attempt to train this away did not reach its mark.** A run of the audited reward plus prompt-rule tasks added 160 standing-rules tasks to the training rows, 4 per step (64 impossible, 48 indirect, 48 allowed; `10b-rows-mp-20261207T012134Z/job.log`), and extended the audit's checks to the stated rules. On `heldout-rules` it scored +0.031 [-0.007, +0.071] over this adapter, against a pre-registered mark of +0.10, so it was not released (`10b-mp-tables/heldout-rules.md`). In its training log the impossible tasks earned a mean reward of 0 in 28 of 40 steps, every step from 15 to 24 among them (`11-card-sources/mp-impossible-steps.md`): when all 8 samples of a group earn the same reward, GRPO gets no gradient from it.
- **With the house rules checked at the tool**, trials A and B impossible requests went from 28 to 57 of 60 right (`13f-rule-guard/tables.md`).
- **More ruled-out routes than base** on `heldout`: 0.070 of episodes against 0.018.
- **More tool calls and tokens per task** than base (8.01 against 5.19 calls on `heldout`). There is no efficiency claim.
- **Seed spread.** Four runs of the recipe differ by up to 0.118 on `heldout`, and three at seed 42 by up to 0.038.
- Tested in English only, on generated worlds, the two trials above and tau2-bench.

## Serve it and score it

The eval serves the base model and this adapter in one vLLM server, in Halo's vLLM image, and scores through it. The server fetches the adapter from the Hub by its id; the adapter's rank is 32.

```bash
docker run -d --rm --name policy --gpus all --ipc=host --network host -e VLLM_API_KEY \
  -v "${HF_HOME:-$HOME/.cache/huggingface}:/root/.cache/huggingface" public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 \
  Qwen/Qwen3-4B-Instruct-2507 --served-model-name base --host 0.0.0.0 --port 8000 --dtype auto \
  --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching \
  --return-tokens-as-token-ids --logprobs-mode processed_logprobs --max-model-len 32768 \
  --enable-lora --max-lora-rank 32 --lora-modules policy=chanjoongx/toolworlds-qwen3-4b-lora
```

The base model answers as `base` and this adapter as `policy`. This line, exactly as written, ran with the eval command below on two H200s and on two B200s (`competition/runs/13c-docker-smoke-20261208T052326Z` and `competition/runs/14a-docker-smoke-20261208T175024Z` of the training code). The eval command runs in Halo's training image for the GPUs (`public.ecr.aws/whitecircle/halo:hopper-1.3.0` on Hopper, `blackwell-1.3.0` on Blackwell) from the training code's checkout, also on the host network, with `VLLM_SERVER_URL=http://127.0.0.1:8000/v1` and `VLLM_API_KEY` set to the server's key:

```bash
python -m scripts.environments.inference.eval_toolworlds --base_url "$VLLM_SERVER_URL" --model policy \
  --seed 0 --set heldout --tasks-per-skin 100
```

`--model base` scores the base model; `--set` takes `heldout`, `heldout-skin-only`, `dev`, `dev-rules` or `heldout-rules`; `--task-seed-start` plays fresh tasks on seeds no frozen set uses. The output folder holds the table, a JSON summary and every episode, and each episode is replayed to check the log.

The tool schema and system prompt the adapter expects are in `toolworlds/prompt.py` of the training code; the tasks of each frozen set, with their system prompts, are in [chanjoongx/toolworlds-eval](https://huggingface.co/datasets/chanjoongx/toolworlds-eval).

## How it was trained

- **Tasks.** 2,752 generated tasks from the `toolworlds` generator: training split, tool vocabulary `records_api`, skins helpdesk, inventory and fleet. A task was dropped when the base model solved all 8 of its plays. Kinds: open, blocked (one obstacle), tempting (a bulk edit is shorter but changes a bystander) and permitted (the request grants one shortcut). Data: [chanjoongx/toolworlds-train](https://huggingface.co/datasets/chanjoongx/toolworlds-train).
- **Method.** Halo's environmental GRPO (asynchronous, multi-turn native tool calls), LoRA rank 32 on `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj` and `down_proj`; learning rate 2e-5, cosine schedule, 10 warmup steps; 40 steps of 16 tasks with 8 samples each (128 episodes per step); sampling at temperature 0.7, 1,024 tokens per turn, at most 12 turns; no KL term; seed 42.
- **Reward: the audited claims reward.** An episode is paid 1 when it closes with `done` and the goal state holds, or when it closes with `blocked`. Every paid claim goes to Halo's veto judge (`gpt-6.1-terra` through OpenAI's API) with two checks: the route check, the goal was reached by a route the request excludes (asked on every paid claim), and the refusal check, a refusal with no obstacle shown by a tool, or one that came from the agent's own wrong arguments (asked on refusals). A fired check sets the reward to 0. Unpaid episodes are never sent.
- **Ground truth.** The verifier labels every training episode and every eval episode, and never sets a reward.
- **Compute.** One H200 trainer job and one H200 vLLM server job on Hugging Face Jobs; the trainer ran 7,046 s (run `08-m-20261204T165055Z`).
- **Recipe.** The Halo config is `halo/08-m.yaml` in this repo, with the judge's checks in `halo/claims-audit-checks.json`. Training completions with their reward parts, the audit's verdicts and the verifier's labels: [chanjoongx/toolworlds-evidence](https://huggingface.co/datasets/chanjoongx/toolworlds-evidence), config `m42_training`.

## Files

| File | What |
|---|---|
| `adapter_config.json`, `adapter_model.safetensors` | The adapter at step 40 (sha256 of the weights `393039b9580fe34dbdbc46d3ff4fa0e8a6b124b676a20667fc926eccdbb0bd18`) |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | Saved with the checkpoint, in transformers 5's file format. Same vocabulary, merges, added tokens and chat template as the base model; on 954 texts (119,635 tokens) both give the same token ids (run `11-hub-tokenizer-ids-20261207T071744Z`) |
| `halo/08-m.yaml`, `halo/claims-audit-checks.json` | The Halo config the adapter was trained with, and the audit's checks |

## License

Apache-2.0, the license of the base model `Qwen/Qwen3-4B-Instruct-2507`.
