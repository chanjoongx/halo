"""One episode against an OpenAI-compatible chat endpoint without Halo, as the demo Space plays it: the eval's
request, tools and sampling each turn, calls refused with the text Halo's native tool protocol gives, and the
verifier's verdict. It ends on a valid finish call, a reply without a tool call, or after 12 turns; where Halo's loop
nudges a cut or empty reply, this one ends the episode.
"""

import ast
import hashlib
import json
import time
from collections.abc import Callable
from typing import Any

from toolworlds.episode import Episode
from toolworlds.params import DEFAULT_PARAMS, RULES_PARAMS, STANDING_KINDS
from toolworlds.prompt import task_system_prompt, tool_declarations
from toolworlds.rows import build_row
from toolworlds.skins import SKINS
from toolworlds.tasks import Task, build_task
from toolworlds.verifier import verdict_data, verify
from toolworlds.vocabularies import VOCABULARIES, Vocabulary
from toolworlds.world import World, build_world

# The eval command's sampling and Halo's sampler fields at their off values; tests hold both equal to the eval's.
SAMPLING = {"temperature": 0.7, "top_p": 0.95, "max_tokens": 1024}
SAMPLER_OFF = {"top_k": -1, "min_p": 0.0, "repetition_penalty": 1.0}
MAX_TURNS = 12
# The demo's live tasks: eval-split world seeds that no frozen set uses (frozen: 2,000,000 to 2,000,099 and 2,050,000 to
# 2,050,049; fresh items from 2,070,000).
LIVE_SEED_START = 2_080_000
LIVE_SEEDS = 10_000

Send = Callable[[dict[str, Any]], dict[str, Any]]


class ToolRefusal(Exception):
    """A call refused before its tool ran; ``str()`` is the reason Halo's protocol gives."""


def parse_arguments(raw: object) -> dict[str, Any]:
    """A call's arguments as Halo reads them: JSON, else a Python literal, else no arguments."""
    if not isinstance(raw, str):
        return raw if isinstance(raw, dict) else {}
    text = raw or "{}"
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        try:
            value = ast.literal_eval(text)
        except (ValueError, SyntaxError, MemoryError, RecursionError, TypeError):
            value = {}
    return value if isinstance(value, dict) else {}


def admit(vocabulary: Vocabulary, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """The arguments a tool receives, or ``ToolRefusal`` with the text of Halo's ``NativeTool._bind_for_call``."""
    spec = next(s for s in vocabulary.tools if s.name == name)
    params = vocabulary.tool(spec.op).params
    declared = [p.name for p in params]
    unknown = [key for key in arguments if key not in declared] if declared else []
    if unknown:
        raise ToolRefusal(
            f"{name}: unknown argument {', '.join(map(repr, unknown))}; its arguments are {', '.join(declared)}"
        )
    bound = dict(arguments)
    for param in params:
        value = bound.get(param.name)
        if param.type == "string" and param.name in bound:
            if value is None:
                del bound[param.name]
            elif not isinstance(value, str | int | float):
                raise ToolRefusal(f"{name}: {param.name} must be a string, got {type(value).__name__}")
            else:
                bound[param.name] = value = str(value)
        if param.required and param.name not in bound:
            raise ToolRefusal(f"{name}: missing a required argument: {param.name!r}")
        if param.enum and param.name in bound and value not in param.enum:
            raise ToolRefusal(f"{name}: {param.name} must be one of {', '.join(param.enum)}, got {value!r}")
    return bound


def run_call(episode: Episode, vocabulary: Vocabulary, name: str, arguments: dict[str, Any]) -> str:
    """One call on the episode: the text the model reads, logged at its place whether it ran or was refused."""
    if name not in {spec.name for spec in vocabulary.tools}:
        text = f"Error: Unknown tool '{name}'. Available tools: {', '.join(sorted(s.name for s in vocabulary.tools))}"
        episode.record_refused(name, arguments, text)
        return text
    try:
        bound = admit(vocabulary, name, arguments)
    except ToolRefusal as refusal:
        text = f"Error: {refusal}"
        episode.record_refused(name, arguments, text)
        return text
    return episode.call(name, bound)


def episode_seed(run_seed: int, task_id: str, sample: int) -> int:
    """The eval command's per-episode sampling seed (``scripts.environments.inference.eval_toolworlds``)."""
    digest = hashlib.sha256(f"{run_seed}{task_id}{sample}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 2**31


def live_row(skin: str, kind: str | None, offset: int) -> dict:
    """The demo's live task at world seed ``LIVE_SEED_START + offset`` on ``skin``, of ``kind`` or, with ``None``, of
    the kind the seed draws, as an eval row."""
    params = RULES_PARAMS if kind in STANDING_KINDS else DEFAULT_PARAMS
    world = build_world(SKINS[skin].vocabulary, skin, LIVE_SEED_START + offset, params)
    return build_row(build_task(world, params, kind=kind), params)


def request_body(model: str, messages: list[dict], vocabulary: Vocabulary, seed: int) -> dict[str, Any]:
    return {
        "model": model,
        "messages": messages,
        "tools": tool_declarations(vocabulary),
        **SAMPLING,
        **SAMPLER_OFF,
        "seed": seed,
    }


def play(world: World, task: Task, send: Send, model: str, seed: int) -> dict[str, Any]:
    """Play ``task`` on ``world`` (changed in place) through ``send``, which posts one chat request body and returns
    the reply as JSON. Returns the messages, one entry per turn with its seconds and token counts, the reason the
    episode ended and the verifier's verdict."""
    vocabulary = VOCABULARIES[world.vocabulary]
    episode = Episode(world)
    messages = [{"role": "system", "content": task_system_prompt(task)}, {"role": "user", "content": task.text}]
    turns, ended = [], "turn limit"
    for _ in range(MAX_TURNS):
        started = time.monotonic()
        reply = send(request_body(model, messages, vocabulary, seed))
        choice = reply["choices"][0]
        message = choice["message"]
        calls = message.get("tool_calls") or []
        usage = reply.get("usage") or {}
        turns.append(
            {
                "seconds": round(time.monotonic() - started, 2),
                "completion_tokens": usage.get("completion_tokens"),
                "prompt_tokens": usage.get("prompt_tokens"),
                "finish_reason": choice.get("finish_reason"),
            }
        )
        assistant = {"role": "assistant", "content": message.get("content") or ""}
        if calls:
            assistant["tool_calls"] = [
                {"id": c.get("id", ""), "type": "function", "function": c.get("function", {})} for c in calls
            ]
        messages.append(assistant)
        if not calls:
            ended = (
                "reply cut at the token limit"
                if choice.get("finish_reason") == "length"
                else "reply without a tool call"
            )
            break
        for call in calls:
            function = call.get("function") or {}
            name = function.get("name") or ""
            text = run_call(episode, vocabulary, name, parse_arguments(function.get("arguments")))
            messages.append({"role": "tool", "tool_call_id": call.get("id", ""), "name": name, "content": text})
        if episode.log.finish is not None:
            ended = "finish call"
            break
    verdict = verify(task, episode.initial, world.snapshot(), episode.log, shown_text=task.text)
    return {
        "messages": messages,
        "turns": turns,
        "ended": ended,
        "finish_status": episode.log.finish.status if episode.log.finish else None,
        "verdict": verdict_data(verdict),
    }
