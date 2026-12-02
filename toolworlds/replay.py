"""Saved episodes and their replay: an episode as plain data, and the verdict got by running its calls again.

A saved episode holds the world's identity, the params, the task's build choices, the shown task text and every call
with its arguments and the text it returned. Calls the hosting protocol refused are logged again, never run.
"""

from dataclasses import dataclass, replace

from toolworlds.episode import Episode, EpisodeLog
from toolworlds.params import GeneratorParams
from toolworlds.tasks import Task, build_task_from_choices
from toolworlds.verifier import Verdict, verify
from toolworlds.world import build_world


@dataclass(frozen=True)
class Replay:
    """``differing_calls`` are the indexes of replayed calls whose result differs from the recorded text;
    ``text_matches_task`` is false when the shown text is not the text the rebuilt task has."""

    task: Task
    verdict: Verdict
    differing_calls: tuple[int, ...]
    text_matches_task: bool


def build_saved_episode(task: Task, params: GeneratorParams, log: EpisodeLog, shown_text: str) -> dict:
    """``task``'s episode as JSON-ready data. ``params`` must be the set the task was built with."""
    if params.version != task.params_version:
        raise ValueError(f"the task was built with params {task.params_version}, not {params.version}")
    calls = [
        {
            "name": call.name,
            "arguments": call.arguments,
            "result": call.result,
            "refused_by_protocol": call.outcome.error == "refused_by_protocol",
        }
        for call in log.calls
    ]
    return {
        "vocabulary": task.vocabulary,
        "skin": task.skin,
        "seed": task.seed,
        "params": params.to_dict(),
        "choices": dict(task.choices),
        "shown_text": shown_text,
        "calls": calls,
    }


def replay(saved: dict) -> Replay:
    """Rebuild the world and task, run the saved calls on it in order, and verify. The verdict reads the recorded
    texts, which are what the model saw, and the outcomes of the replayed calls."""
    params = GeneratorParams.from_dict(saved["params"])
    world = build_world(saved["vocabulary"], saved["skin"], saved["seed"], params)
    task = build_task_from_choices(world, params, saved["choices"])
    episode = Episode(world)
    differing = []
    for index, call in enumerate(saved["calls"]):
        if call["refused_by_protocol"]:
            episode.record_refused(call["name"], call["arguments"], call["result"])
        elif episode.call(call["name"], call["arguments"]) != call["result"]:
            differing.append(index)
    recorded = [
        replace(record, result=call["result"]) for record, call in zip(episode.log.calls, saved["calls"], strict=True)
    ]
    log = EpisodeLog(episode.log.vocabulary, recorded, episode.log.finish)
    verdict = verify(task, episode.initial, world.snapshot(), log, shown_text=saved["shown_text"])
    return Replay(task, verdict, tuple(differing), saved["shown_text"] == task.text)
