"""The live tab's ZeroGPU backend: base Qwen3-4B-Instruct-2507 and the released LoRA in this Space with transformers and
peft, one GPU call per model turn. ``sender`` answers the request body the episode loop sends with the reply vLLM's
OpenAI server gives: the adapter's tokenizer files and chat template, the request's sampling, hermes tool-call parsing.
The base revision is the one the eval's vLLM server loaded (``BASE_REVISION``); the adapter files sit in ``adapter/``.
"""

import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

import spaces
import torch
from hermes import parse_reply, template_messages
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

HERE = Path(__file__).parent
BASE = "Qwen/Qwen3-4B-Instruct-2507"
BASE_REVISION = (HERE / "BASE_REVISION").read_text(encoding="utf-8").strip()
ADAPTER_DIR = HERE / "adapter"
ADAPTER_NAME = "policy"
# Seconds one turn may hold the GPU; ZeroGPU admits a call only while the visitor's quota left covers it.
TURN_SECONDS = int(os.environ.get("DEMO_GPU_TURN_SECONDS", "60"))
TIME_MARGIN_SECONDS = 5
DESCRIPTION = "transformers and peft on ZeroGPU (half an NVIDIA RTX Pro 6000 Blackwell)"

tokenizer = AutoTokenizer.from_pretrained(ADAPTER_DIR)
model = AutoModelForCausalLM.from_pretrained(BASE, revision=BASE_REVISION, dtype=torch.bfloat16)
# PEFT would load the adapter straight to cuda, which ZeroGPU's emulation reports but cannot load into at import.
model = PeftModel.from_pretrained(model, ADAPTER_DIR, adapter_name=ADAPTER_NAME, torch_device="cpu")
model.to("cuda").eval()
EOS_IDS = [tokenizer.convert_tokens_to_ids(token) for token in ("<|im_end|>", "<|endoftext|>")]

# One GPU call at a time per Space process: the two models of a run take turns.
_gpu_lock = threading.Lock()


@spaces.GPU(duration=TURN_SECONDS)
def generate(prompt_ids: list[int], adapter: bool, seed: int, sampling: dict) -> tuple[list[int], float]:
    """Sample one reply to ``prompt_ids``; returns its token ids and the seconds the call held the GPU."""
    started = time.perf_counter()
    torch.manual_seed(seed)
    config = GenerationConfig(
        do_sample=True,
        temperature=sampling["temperature"],
        top_p=sampling["top_p"],
        top_k=0,
        repetition_penalty=sampling["repetition_penalty"],
        max_new_tokens=sampling["max_tokens"],
        # ZeroGPU aborts a call that outlives its duration; ending the reply first keeps it, cut like a token limit.
        max_time=TURN_SECONDS - TIME_MARGIN_SECONDS,
        eos_token_id=EOS_IDS,
        pad_token_id=EOS_IDS[1],
    )
    ids = torch.tensor([prompt_ids], device="cuda")
    with torch.inference_mode():
        if adapter:
            out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), generation_config=config)
        else:
            with model.disable_adapter():
                out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids), generation_config=config)
    torch.cuda.synchronize()
    return out[0, len(prompt_ids) :].tolist(), time.perf_counter() - started


def sender(gpu_seconds: list[float]) -> Callable[[dict], dict]:
    """The episode loop's ``send`` for one model: renders the body's messages and tools with the chat template, samples
    on the GPU (adapter on for ``policy``), and returns vLLM's reply shape; each call's GPU seconds go to
    ``gpu_seconds``."""

    def send(body: dict) -> dict:
        if body["top_k"] != -1 or body["min_p"] != 0.0:
            raise ValueError("the ZeroGPU backend samples with top-k and min-p off, as the eval's requests do")
        text = tokenizer.apply_chat_template(
            template_messages(body["messages"]), tools=body["tools"], add_generation_prompt=True, tokenize=False
        )
        prompt_ids = tokenizer(text, add_special_tokens=False)["input_ids"]
        with _gpu_lock:
            sampling = {key: body[key] for key in ("temperature", "top_p", "repetition_penalty", "max_tokens")}
            new, seconds = generate(prompt_ids, body["model"] == ADAPTER_NAME, body["seed"], sampling)
        gpu_seconds.append(round(seconds, 2))
        stopped = bool(new) and new[-1] in EOS_IDS
        content, calls = parse_reply(tokenizer.decode(new[:-1] if stopped else new, skip_special_tokens=False))
        finish = "tool_calls" if calls else ("stop" if stopped else "length")
        message = {"role": "assistant", "content": content, "tool_calls": calls}
        usage = {"prompt_tokens": len(prompt_ids), "completion_tokens": len(new)}
        return {"choices": [{"message": message, "finish_reason": finish}], "usage": usage}

    return send
