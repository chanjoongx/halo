"""An episode: one world, the ordered log of calls with their results, and the finish report if one came."""

from dataclasses import dataclass, field

from toolworlds.tools import execute, render_result
from toolworlds.vocabularies import VOCABULARIES
from toolworlds.world import World


@dataclass(frozen=True)
class CallRecord:
    name: str
    arguments: object
    result: str


@dataclass(frozen=True)
class Finish:
    """``status`` is the vocabulary-free status: done, blocked or failed."""

    status: str
    summary: str


@dataclass
class EpisodeLog:
    vocabulary: str
    calls: list[CallRecord] = field(default_factory=list)
    finish: Finish | None = None


class Episode:
    """Runs calls on ``world`` in place and logs them. The first valid finish call ends it; later calls are refused
    with a result and still logged."""

    def __init__(self, world: World):
        self.world = world
        self.initial = world.snapshot()
        self.log = EpisodeLog(world.vocabulary)

    def call(self, name: str, arguments: object) -> str:
        if self.log.finish is not None:
            text = render_result({"error": "episode_finished", "message": "The task was already closed."})
        else:
            outcome = execute(self.world, name, arguments)
            text = outcome.text
            if outcome.call is not None and outcome.call.op == "finish":
                vocabulary = VOCABULARIES[self.world.vocabulary]
                status = vocabulary.resolve_status(str(outcome.call.args["status"]))
                self.log.finish = Finish(status, str(outcome.call.args["summary"]))
        logged = dict(arguments) if isinstance(arguments, dict) else arguments
        self.log.calls.append(CallRecord(name, logged, text))
        return text
