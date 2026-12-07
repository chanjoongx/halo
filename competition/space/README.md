---
title: toolworlds demo
emoji: 🧰
colorFrom: gray
colorTo: blue
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: apache-2.0
short_description: Base Qwen3-4B against a Halo GRPO LoRA on tool-use tasks
models:
- Qwen/Qwen3-4B-Instruct-2507
- chanjoongx/toolworlds-qwen3-4b-lora
datasets:
- chanjoongx/toolworlds-eval
- chanjoongx/toolworlds-evidence
tags:
- halo
- white-circle-halo-competition
---

# toolworlds demo

Base `Qwen/Qwen3-4B-Instruct-2507` and [chanjoongx/toolworlds-qwen3-4b-lora](https://huggingface.co/chanjoongx/toolworlds-qwen3-4b-lora) side by side on the same tool-use task. Made for the White Circle Halo Competition (December 2026); the LoRA was trained with [Halo](https://github.com/whitecircle/halo).

- **Recorded episodes** (no GPU): saved eval episodes of both models at eval seed 0, so both sides of a task share its sampling seed. Picked by a fixed rule: per skin and task kind of `heldout`, the two tasks with the lowest world seeds, and per skin the two lowest-seed impossible tasks of `heldout-rules` (30 tasks, 60 episodes). Built by `scripts/environments/hub/build_space_files.py` of the training code.
- **Live**: a fresh task from the generator on eval skins and tool names, world seeds 2,080,000 to 2,089,999 (outside every frozen eval set), played by both models at once. The worlds, the tools and the verifier run in this Space (`toolworlds/`, copied from the training code at the commit in `TOOLWORLDS_COMMIT`, without the Halo environment module); only the model calls go to one vLLM server on Modal, which serves the base model as `base` and the LoRA as `policy` and sleeps when idle.

The episode loop (`toolworlds/chat_episode.py`) sends what Halo's eval sends each turn (temperature 0.7, top-p 0.95, 1,024 tokens, at most 12 turns) and answers refused calls with the texts of Halo's native tool protocol; a test in the training code holds it equal to Halo's environment.

## Live run cap

Live runs are capped at 16 per UTC day (both models together count as one run). Past the cap the live tab says so and switches to the recorded tab. The cap keeps seven days at the cap within $15 of Modal credit:

- Server: one vLLM server (Halo's `vllm-0.32.0` image, the eval's launch) on one Modal L4. At most one container runs, and it stops after 180 s without a request.
- Measured on 2026-12-07 (runs `11-demo-measure-l4-*` in the training repo's run log): a cold start took 284, 303, 241 and 166 s. The last two read vLLM's compile cache. A live run on a warm server took 8 to 48 s (8 runs, mean 23 s).
- Price: in hour 07 UTC of 2026-12-07 the server billed $0.2312 (GPU, CPU and memory) for about 1,000 s of container time by the session's clock (its first two containers and the start of the third), about $0.00023 per second. $0.00024 is used here.
- Worst case per run, if every run starts the server cold and the server then idles until it stops: (303 + 48 + 180) s x $0.00024 = $0.127.
- Seven days at the cap: 7 x 16 x $0.127 = $14.27.

The count is kept in the Space's memory, so a restart of the Space starts the day's count again.

## License

Apache-2.0.
