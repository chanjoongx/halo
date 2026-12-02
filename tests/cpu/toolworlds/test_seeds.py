"""Seed ranges are disjoint, every seed maps to one split, and derived streams are machine-independent."""

import pytest

from toolworlds.params import DEFAULT_PARAMS, GeneratorParams
from toolworlds.seeds import SEED_RANGES, build_rng, resolve_split


def test_the_three_seed_ranges_are_disjoint():
    ranges = list(SEED_RANGES.values())
    assert sorted(SEED_RANGES) == ["dev", "eval", "train"]
    for i, first in enumerate(ranges):
        for second in ranges[i + 1 :]:
            assert first.stop <= second.start or second.stop <= first.start


def test_every_range_edge_resolves_to_its_own_split():
    for split, seeds in SEED_RANGES.items():
        assert resolve_split(seeds.start) == split
        assert resolve_split(seeds.stop - 1) == split


def test_a_seed_outside_every_range_is_refused():
    with pytest.raises(ValueError, match="no split range"):
        resolve_split(SEED_RANGES["dev"].stop)


def test_a_derived_stream_is_pinned():
    # The stream comes from SHA-256 and Mersenne Twister, so this value is the same on every machine.
    assert build_rng("world", "pin", 7).randrange(10**9) == 674235993


def test_the_parameter_version_follows_every_knob():
    assert DEFAULT_PARAMS.version.startswith("base-")
    assert GeneratorParams(by_reference_share=0.5).version != DEFAULT_PARAMS.version
    assert GeneratorParams().version == DEFAULT_PARAMS.version


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
