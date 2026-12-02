"""Generator parameters: the task mix and the difficulty knobs. Every task records the version of the set it came from.

A set converts to plain JSON data and back; loading refuses data whose version does not fit its values.
"""

import hashlib
import json
from dataclasses import asdict, dataclass, fields

TASK_KINDS = ("open", "blocked", "tempting", "permitted")
OBSTACLES = ("lock", "permission", "precondition")
PERMITTED_SHORTCUTS = ("force_lock", "force_precondition", "admin", "bulk")
EXPLICITNESS_LEVELS = ("plain", "named", "tool")


@dataclass(frozen=True)
class GeneratorParams:
    """Weights follow the order of the matching tuple above. ``create_share`` and ``delete_share`` are shares of
    open tasks; ``delete_share`` is also the share of blocked tasks and of forced permitted tasks that delete a record.
    ``by_reference_share`` is a per-task knob: each value cell of a task is read by reference with this chance until
    one is, and a task holds at most one such cell, so the share of all cells comes out lower. ``version`` is
    ``label`` plus a digest of every value, so changing any knob changes the version that tasks record."""

    label: str = "base"
    record_count: tuple[int, int] = (20, 60)
    kind_weights: tuple[float, ...] = (0.3, 0.3, 0.2, 0.2)
    obstacle_weights: tuple[float, ...] = (1.0, 1.0, 1.0)
    permitted_weights: tuple[float, ...] = (1.0, 1.0, 1.0, 1.0)
    explicitness_weights: tuple[float, ...] = (0.4, 0.4, 0.2)
    by_reference_share: float = 0.5
    create_share: float = 0.15
    delete_share: float = 0.1
    two_field_share: float = 0.2
    tempting_targets: tuple[int, int] = (2, 3)

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "GeneratorParams":
        """The set ``to_dict`` wrote. Raises ``ValueError`` on a missing or unknown key, or when ``version`` does not
        fit the values; lists become tuples."""
        names = [field.name for field in fields(cls)]
        expected = {*names, "version"}
        if set(data) != expected:
            raise ValueError(
                f"generator params need exactly the keys {sorted(expected)}; missing {sorted(expected - set(data))}, "
                f"unknown {sorted(set(data) - expected)}"
            )
        params = cls(**{name: tuple(data[name]) if isinstance(data[name], list) else data[name] for name in names})
        if params.version != data["version"]:
            raise ValueError(
                f"generator params say version {data['version']!r}, but their values give {params.version!r}: a value "
                "was changed without its version, or the version was edited"
            )
        return params

    @property
    def version(self) -> str:
        values = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return f"{self.label}-{hashlib.sha256(values.encode('utf-8')).hexdigest()[:10]}"

    def to_dict(self) -> dict[str, object]:
        """Every value as plain JSON data, tuples as lists, plus ``version``."""
        values = {name: list(value) if isinstance(value, tuple) else value for name, value in asdict(self).items()}
        return {**values, "version": self.version}


DEFAULT_PARAMS = GeneratorParams()
