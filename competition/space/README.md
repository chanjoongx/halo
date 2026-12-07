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

COST_NOTE

## License

Apache-2.0.
