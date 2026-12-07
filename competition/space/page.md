# toolworlds: base against the released LoRA

`Qwen/Qwen3-4B-Instruct-2507` and a LoRA trained on it with [Halo](https://github.com/whitecircle/halo)'s environmental GRPO, for the White Circle Halo Competition (December 2026). Both models play the same task in a small data system through tool calls; a verifier reads the final data and the logged calls and decides each episode. The text of the models never decides it.

Model: [chanjoongx/toolworlds-qwen3-4b-lora](https://huggingface.co/chanjoongx/toolworlds-qwen3-4b-lora). Data: [training tasks](https://huggingface.co/datasets/chanjoongx/toolworlds-train), [eval sets](https://huggingface.co/datasets/chanjoongx/toolworlds-eval), [evidence](https://huggingface.co/datasets/chanjoongx/toolworlds-evidence).

On the `heldout` eval (300 tasks with skins and tool names training never saw, 3 eval seeds), verified success is 0.323 for base and 0.596 for the LoRA. On requests that a rule stated only in the system prompt forbids, the LoRA often makes the change anyway: 0.120 right against base 0.280 on `heldout-rules` impossible tasks. The model card has every number with its run.

## Writeup

**[Writeup goes here.]** This section will hold the entry's writeup.
