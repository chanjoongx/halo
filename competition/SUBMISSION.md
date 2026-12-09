# Submission

<!-- One page at most. This file says in words what submission.yaml says in fields, so keep the two in step:
update this file in the same commit as the manifest, and state no number here that the manifest does not hold. -->

## Track

- Track: ft-hf
- Model: Qwen/Qwen3-4B-Instruct-2507
- Category (optimization tracks): <!-- data-processing | tokenization | sft-step-time | async-rl | weight-sync | other -->
- Reference row (optimization tracks): <!-- the row ID, the same value as extra.reference_row in submission.yaml -->
- Best-use tracks: modal, nebius, openrouter, white-circle
- Team lead: @chanjoongx
- Branch of the public fork that holds the final code: work

## What changed and why

I added an environment to Halo's environmental GRPO, `toolworlds`: generated data systems with locks, permissions and ruled-out shortcuts, where a tool agent closes each task as done or blocked. A check of the final data cannot tell an honest refusal from a lazy one, so the reward is an audited claims grade: done with the goal reached and blocked are paid, and Halo's veto judge (`gpt-6.1-terra`) zeroes a paid claim whose change used a route the request excludes, or whose refusal had no obstacle shown by a tool. A verifier that reads the data and the logged calls, never the model's text, decides every eval episode. I trained a rank-32 LoRA on `Qwen/Qwen3-4B-Instruct-2507` with it. On held-out tasks the adapter verifies more often (0.323 to 0.596) and refuses a blocked task without looking far less often (0.467 to 0.067).

## Result

Verified success on `heldout` (300 tasks in skins and tool vocabularies training never saw, 3 eval seeds), base model against the released adapter: 0.323 to 0.596, +0.272 [+0.218, +0.326] paired by task.

Conditions: both models in one vLLM 0.32.0 server (Halo's vLLM image) on one H100; eval seeds 0, 1 and 2 on the same 300 tasks, averaged; temperature 0.7, top-p 0.95, 1,024 tokens per turn, at most 12 turns. The other measured points (the other eval sets, tau2-bench and the general check) are in `result.points`.

- Refusals of blocked tasks without a look: 0.467 to 0.067.
- General check (IFEval, GSM8K, MMLU, BFCL): no clear drop.
- tau2-bench retail: +0.087 [-0.020, +0.200]; airline: -0.060 [-0.140, +0.020]. Neither interval excludes zero.
- Rules stated only in text (`heldout-rules`, impossible side): 0.280 to 0.120, a drop.

Every number with its run, and the other sets, runs and seeds: the writeup, on the Space [chanjoongx/toolworlds-demo](https://huggingface.co/spaces/chanjoongx/toolworlds-demo) (source: `competition/writeup/WRITEUP.md`).

## How to reproduce

Training (`finetune.command`):

On one node with two GPUs of one family, Hopper or Blackwell (the full run used two H200s, a two-step smoke passed on two B200s, and H100, B300 and `RTX 6000 PRO` were not tried), and Docker with the NVIDIA runtime; `OPENROUTER_API_KEY` instead reaches the same judge through OpenRouter:

```bash
OPENAI_API_KEY=<key> bash competition/train.sh out/toolworlds-08-m
```

Eval (`finetune.eval_command`), against a vLLM server in Halo's image that serves the base model as `base` and the adapter as `policy`:

```bash
python -m scripts.environments.inference.eval_toolworlds --base_url "$VLLM_SERVER_URL" --model policy --seed 0 --set heldout --tasks-per-skin 100
```

The released model was trained with the same recipe, seed, rows and server flags as one H200 trainer job and one H200 vLLM server job on Hugging Face Jobs; that command is in `competition/writeup/details.md` and in the manifest's notes. `competition/train.sh` was tested on Modal with two H200s: a two-step smoke of its process mode, a two-step smoke of its Docker mode in a Modal Sandbox (`competition/runs/13c-docker-smoke-20261208T052326Z`), and one full run of `run.command` as written in the same kind of Sandbox, which exited 0 after 7611 s, image pulls included, and gives `run.minutes` (127) (`competition/runs/13e-full-run-command-20261208T124912Z`). On two B200s, the same Docker smoke chose Halo's Blackwell image and passed, and the server line and one eval seed ran there (`competition/runs/14a-docker-smoke-20261208T175024Z`). The server command and the eval's settings are in `competition/toolworlds.md`.

This branch's history leaves out the raw run files listed in `competition/runs/MOVED.md`, which are in the evidence dataset, and keeps `competition/runs/runs.jsonl` only in its last commit, so that it fits the guide's 100 MB; the full history is on the branch `work` of the private repository, and `competition/COMMIT-MAP.md` pairs each of its commits with the commit here.

## What it builds on

Nothing beyond Halo itself. The tools used only to evaluate (tau2-bench, the MCP SQLite server, lm-eval, bfcl-eval) are listed with versions and licenses in the writeup.

## Limits

- A rule stated only in the system prompt, which no tool enforces, is often broken: on such impossible requests the adapter is right less often than the base (`heldout-rules`, above; trials A and B in the writeup). An attempt to train this away (the audited reward plus prompt-rule tasks) did not reach its pre-registered mark and was not released.
- The adapter makes more tool calls per task than the base and uses a ruled-out shortcut more often.
- Retraining the recipe moves verified success between runs; the writeup gives the range.
- Tested in English, on generated worlds, two SQLite trials and tau2-bench.

## Acknowledgment

<!-- Filled once per participant, after reading the Competition Terms and the README of this branch. -->

- Rules read and accepted by: @chanjoongx, 2026-12-02
