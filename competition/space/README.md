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
- **Live**: a fresh task from the generator on eval skins and tool names, world seeds 2,080,000 to 2,089,999 (outside every frozen eval set), played by both models at once. The worlds, the tools and the verifier run in this Space (`toolworlds/`, copied from the training code at the commit in `TOOLWORLDS_COMMIT`, without the Halo environment module). The models run here too, on ZeroGPU: the base model at the revision in `BASE_REVISION` with `transformers`, and the LoRA (`adapter/`, the released files with their tokenizer and chat template) with `peft`, one GPU call per model turn.

The episode loop (`toolworlds/chat_episode.py`) sends what Halo's eval sends each turn (temperature 0.7, top-p 0.95, 1,024 tokens, at most 12 turns) and answers refused calls with the texts of Halo's native tool protocol; a test in the training code holds it equal to Halo's environment. `hermes.py` reads tool calls out of a reply the way vLLM's hermes parser does.

**The reported results come from vLLM, and the live tab samples with `transformers`.** The two engines sample differently, so a live run and an eval run of the same task can end differently. On 2026-12-07 the same 10 live tasks were played on both (runs `11b-hub-space-check-20261207T124602Z` and `11b-demo-modal-runs-*` in the training repo's run log). Neither engine produced a parse failure or a broken tool call. Verified success agreed on 8 of 10 base episodes and 9 of 10 LoRA episodes, and the prompt this Space builds each turn had the same token count as vLLM's on all 105 turns compared.

## ZeroGPU and the Modal fallback

- GPU time counts against the visitor's daily ZeroGPU quota (2 minutes signed out, 5 minutes on a free account). In the 10 runs above a run (both models) used 18 to 41 s of GPU time, median 28 s; the longest single call took 7.9 s. Each call asks for 60 s.
- After a restart the Space was running in 39 s and answered 7 s after the click.
- If ZeroGPU cannot finish a run, the live tab says why and plays the run again on one vLLM server on Modal (Halo's `vllm-0.32.0` image, the eval's launch, one L4), and names the engine that served it. Such runs are capped at 16 per UTC day (both models together count as one run); past the cap the live tab says so and switches to the recorded tab. The Modal server sleeps when idle, so a fallback run can wait for a cold start: 166 to 303 s when measured.
- The cap keeps seven days at the cap within $15 of Modal credit. Price: in hour 07 UTC of 2026-12-07 the server billed $0.2312 (GPU, CPU and memory) for about 1,000 s of container time, about $0.00023 per second; $0.00024 is used here. Worst case per run, if every run starts the server cold and it then idles until it stops after 180 s: (303 + 48 + 180) s x $0.00024 = $0.127. Seven days at the cap: 7 x 16 x $0.127 = $14.27.

The count is kept in the Space's memory, so a restart of the Space starts the day's count again.

## License

Apache-2.0.
