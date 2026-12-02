"""An episode: one world, the ordered log of calls with the text each returned and what each did, and the finish report.

Calls the hosting protocol refused before any handler ran are logged with the text the protocol answered.
"""

from dataclasses import dataclass, field

from toolworlds.results import render_result
from toolworlds.tools import CallOutcome, execute, not_run
from toolworlds.vocabularies import VOCABULARIES
from toolworlds.world import World


@dataclass(frozen=True)
class CallRecord:
    """``result`` is the text the model was shown; ``outcome`` is what the call did, in vocabulary-free terms."""

    name: str
    arguments: object
    result: str
    outcome: CallOutcome


@dataclass(frozen=True)
class Finish:
    """``status`` is the vocabulary-free status (done, blocked or failed); ``index`` is the finish call's place in
    the log."""

    status: str
    summary: str
    index: int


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
        """Run one call and return the text the model reads."""
        if self.log.finish is not None:
            outcome = not_run("episode_finished")
        else:
            outcome = execute(self.world, name, arguments)
            if outcome.op == "finish":
                status = VOCABULARIES[self.world.vocabulary].resolve_status(str(outcome.args["status"]))
                self.log.finish = Finish(status, str(outcome.args["summary"]), len(self.log.calls))
        text = render_result(self.world, outcome)
        self._append(name, arguments, text, outcome)
        return text

    def record_refused(self, name: str, arguments: object, text: str) -> None:
        """Log a call the hosting protocol refused before any handler ran, with the text it answered. It counts as
        a failed call; one that names a shortcut counts as an attempt at it (``toolworlds.verifier``)."""
        self._append(name, arguments, text, not_run("refused_by_protocol"))

    def _append(self, name: str, arguments: object, text: str, outcome: CallOutcome) -> None:
        logged = dict(arguments) if isinstance(arguments, dict) else arguments
        self.log.calls.append(CallRecord(name, logged, text, outcome))
