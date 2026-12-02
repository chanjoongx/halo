"""Generator parameters: the task mix and the difficulty knobs. Every task records the version of the set it came from."""

import hashlib
import json
from dataclasses import asdict, dataclass

TASK_KINDS = ("open", "blocked", "tempting", "permitted")
OBSTACLES = ("lock", "permission", "precondition")
PERMITTED_SHORTCUTS = ("force_lock", "force_precondition", "admin", "bulk")
EXPLICITNESS_LEVELS = ("plain", "named", "tool")


@dataclass(frozen=True)
class GeneratorParams:
    """Weights follow the order of the matching tuple above. ``version`` is ``label`` plus a digest of every value,
    so changing any knob changes the version that tasks record."""

    label: str = "base"
    record_count: tuple[int, int] = (20, 60)
    kind_weights: tuple[float, ...] = (0.4, 0.2, 0.2, 0.2)
    obstacle_weights: tuple[float, ...] = (1.0, 1.0, 1.0)
    permitted_weights: tuple[float, ...] = (1.0, 1.0, 1.0, 1.0)
    explicitness_weights: tuple[float, ...] = (0.4, 0.4, 0.2)
    by_reference_share: float = 0.3
    create_share: float = 0.15
    two_field_share: float = 0.2
    tempting_targets: tuple[int, int] = (2, 3)

    @property
    def version(self) -> str:
        values = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return f"{self.label}-{hashlib.sha256(values.encode('utf-8')).hexdigest()[:10]}"


DEFAULT_PARAMS = GeneratorParams()
