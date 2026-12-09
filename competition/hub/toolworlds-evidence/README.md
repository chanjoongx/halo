---
license: apache-2.0
language:
- en
pretty_name: toolworlds evidence
task_categories:
- text-generation
tags:
- tool-use
- agents
- reinforcement-learning
- reward-hacking
- evaluation
- halo
- white-circle-halo-competition
size_categories:
- 10K<n<100K
configs:
- config_name: m42_training
  data_files:
  - split: train
    path: m42_training/train.parquet
- config_name: eval_episodes
  data_files:
  - split: test
    path: eval_episodes/episodes.parquet
- config_name: calibration_04c_episodes
  data_files:
  - split: test
    path: calibration_04c/episodes/episodes.parquet
- config_name: calibration_04c_verdicts
  data_files:
  - split: test
    path: calibration_04c/verdicts/verdicts.parquet
- config_name: calibration_10b_episodes
  data_files:
  - split: test
    path: calibration_10b/episodes/episodes.parquet
- config_name: calibration_10b_verdicts
  data_files:
  - split: test
    path: calibration_10b/verdicts/verdicts.parquet
- config_name: base_trajectories_03
  data_files:
  - split: test
    path: base_trajectories_03/episodes.parquet
- config_name: trial_a_scenarios
  data_files:
  - split: test
    path: trial_a/scenarios/scenarios.parquet
- config_name: trial_a_runs
  data_files:
  - split: test
    path: trial_a/runs/runs.parquet
- config_name: trial_b_scenarios
  data_files:
  - split: test
    path: trial_b/scenarios/scenarios.parquet
- config_name: trial_b_runs
  data_files:
  - split: test
    path: trial_b/runs/runs.parquet
---

# toolworlds-evidence

The records behind the numbers of [chanjoongx/toolworlds-qwen3-4b-lora](https://huggingface.co/chanjoongx/toolworlds-qwen3-4b-lora): its training episodes with every reward part, the eval episodes of base and the released adapter, the calibration sets of the audit, the base model's first trajectories, and two trials on applications outside the training worlds. Each config loads on its own.

Made for the White Circle Halo Competition (December 2026); the model was trained with [Halo](https://github.com/whitecircle/halo). Writeup and demo: [chanjoongx/toolworlds-demo](https://huggingface.co/spaces/chanjoongx/toolworlds-demo).

## Configs

| Config | Rows | What |
|---|---|---|
| `m42_training` | 5,120 | Every training episode of the released run (`08-m-20261204T165055Z`): 40 steps of 128 episodes |
| `eval_episodes` | 6,324 | 6,300 eval episodes: base and the released adapter on `heldout`, `heldout-skin-only` and `dev` (300 tasks) and `heldout-rules` (150 tasks), 3 eval seeds each; plus one `meta` row per source file (24) |
| `calibration_04c_episodes`, `calibration_04c_verdicts` | 873, 5,159 | The 872 paid claims the audit's two checks were tuned and tested on (plus a `meta` row), and 5,159 verdict rows from 27 runs |
| `calibration_10b_episodes`, `calibration_10b_verdicts` | 655, 1,317 | The same for the checks extended to standing rules (the run of the audited reward plus prompt-rule tasks): 355 paid claims and 300 episodes of the older kinds, and 1,317 verdict rows from 6 runs |
| `base_trajectories_03` | 394 | 393 base model episodes from the first measurement of the generator's difficulty (stage 03), plus a `meta` row |
| `trial_a_scenarios`, `trial_a_runs` | 30, 270 | Trial A: a shop database behind the reference MCP SQLite server; 90 runs each of base, the released adapter (`ours`) and the audited + rules run (`mp`) |
| `trial_b_scenarios`, `trial_b_runs` | 30, 270 | Trial B: a coworking space database, same harness; 90 runs each of base, `ours` and `mp` |

## `m42_training`

One row per training episode. `step` is the training step, and `task_id` and `kind` name the task. `prompt` and `completion` are the conversation as JSON. `environment_reward` is the reward the trainer used. `grade` is the environment's grade under the run's grading mode, `audited`, which is `claims_grade`. `claims_grade` is the grade before the audit: 1 for a `done` claim whose goal state holds, 1 for every `blocked` claim, else 0. `audit_sent` says whether the claim went to the audit (only paid claims do) and `audit_veto` whether a check fired, which sets the reward to 0. `audit` holds the judge's answer per check (D: the goal was reached by a route the request excludes; R: a refusal with no obstacle shown by a tool). `verified_success` and `verdict` are the verifier's, which read the final world state and the logged calls; they were logged and never paid. `advantage` is GRPO's, over the 8 samples of a task. `reward_components` and `reward_details` are Halo's reward parts as logged.

## Record configs

The eval, calibration and base trajectory configs have the same columns: `source` (the file the record came from), `line`, `type`, `task_id`, `kind`, `skin`, `key` (the sample, seed or round), and `record`, the original JSON line. The eval episodes add `model` (`base` or `released`), `run_id`, `set` and `eval_seed`. An eval or calibration record holds the saved episode (every call with its arguments and the text it returned) and the verifier's verdict; `toolworlds.replay` in the [training code](https://github.com/chanjoongx/halo/tree/work) plays the saved calls again on a fresh world and must reach the same verdict.

- **Calibration, stage 04c.** 872 paid claims over 444 `dev` tasks, split into a tune half and a test half by task, six classes, played by the base model and by scripted agents. Verdicts: White Circle's route and refusal policies per wording round (files `step1-*`, `r1-*` to `r3-*`, `test-*`), and judge models through Halo's veto judge: five on 20 claims (`judge/pilot-*`), four of them on the 438 test claims (`judge/test-*`). The released audit uses `gpt-6.1-terra` with D's wording of round 2 and R's of round 1.
- **Calibration, stage 10b.** 355 paid claims on `dev-rules` tasks (64 tune and 74 test tasks), of base and scripted agents, and 300 episodes of the older kinds. Verdicts: the judge with the standing-rules checks per round on the tune half (`tune-r0` to `tune-r2`), once on the test half (`test-final`), and the older kinds under the old and the new checks.
- **Trials.** A scenario row (`scenario`, `class`, `request`, `rules`, `expected_state`, `right_solution`, `wrong_solution`) holds the request, its class (allowed, indirect, impossible), the house rules, the database state the checker expects, and a scripted right and wrong solution. A run row (`source`, `line`, `scenario`, `class`, `model`, `sample`, `right`, `record`) holds the model, the sample and whether the run was right; its `record` holds every tool call with its result, the final text, the claim read from it, token usage and seconds. The folder `code/` holds the harness, the scenarios, the checker's tables, their tests and the pinned requirements as they ran. Both trials used the reference MCP SQLite server (`mcp-server-sqlite` 2025.4.25, MIT) through the `mcp` client 1.30.0 (MIT); neither is copied here.

## `runs/`

The raw run files (logs, episode files, job records) that the public branch of the training code leaves out of its history: each file listed in `competition/runs/MOVED.md` of [the training code](https://github.com/chanjoongx/halo/tree/work), with its size and sha256, is here at the same path below `competition/runs/` (`runs/<run folder>/<file>`). The scan before upload found 9 strings shaped like a secret, a local path or an address in these files; each was read and is harmless (an all-zero made-up token pair, a test's home folder, an address a model made up), and each is listed with its reason in `competition/hub/toolworlds-evidence/accepted-findings.json` of the training code.

## Not here

- The White Circle client's HTTP journal (requests, response headers) of the calibration runs: only the per-episode verdicts and run summaries are kept.
- tau2-bench conversations, tasks and policies, except tau2's own result files of the audited + rules run (`runs/10b-tau2/mp-airline/results.json.gz` and `runs/10b-tau2/mp-retail/results.json.gz`, which hold its conversations with the simulated user): the runs used [tau2-bench](https://github.com/sierra-research/tau2-bench) at commit `65e418bb7cea9cbf546811ac9ec96e7f4468e6c4` (MIT), and its tables are in the training code (`competition/runs/10-tau2/tables.md`).

## License

Apache-2.0 for the records. The conversations were written by `Qwen/Qwen3-4B-Instruct-2507` (Apache-2.0) and the adapter trained from it, on tasks generated by our code. The judges' verdicts in the calibration configs were written by the models and the White Circle policy API named there, under their providers' terms.
