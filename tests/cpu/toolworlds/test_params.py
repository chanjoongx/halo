"""Generator parameters as data: a set survives a trip through JSON with its version, loading refuses a missing or
unknown key and a version that does not fit the values, and the standing knobs stay out of a set that leaves them at
their defaults, so the frozen version is unchanged."""

import dataclasses
import json

import pytest

from toolworlds.params import DEFAULT_PARAMS, RULES_PARAMS, GeneratorParams
from toolworlds.tasks import build_task
from toolworlds.world import build_world

CUSTOM = GeneratorParams(label="hard", kind_weights=(0.1, 0.3, 0.3, 0.3), tempting_targets=(3, 4))


def test_a_set_survives_a_json_round_trip(subtests):
    for params in (DEFAULT_PARAMS, CUSTOM, RULES_PARAMS):
        with subtests.test(params.label):
            loaded = GeneratorParams.from_dict(json.loads(json.dumps(params.to_dict())))
            assert loaded == params and loaded.version == params.version
            world = build_world("records_api", "helpdesk", 11, loaded)
            assert build_task(world, loaded) == build_task(build_world("records_api", "helpdesk", 11, params), params)


def test_the_dict_is_plain_data_with_the_version():
    data = DEFAULT_PARAMS.to_dict()
    assert data["version"] == DEFAULT_PARAMS.version == "base-881a09e755"
    assert json.loads(json.dumps(data)) == data
    extensions = {"standing_weights", "family_weights", "rule_count", "limit_excess", "rule_wording_weights"}
    assert set(data) == {field.name for field in dataclasses.fields(GeneratorParams)} - extensions | {"version"}
    rules = RULES_PARAMS.to_dict()
    assert set(rules) - set(data) == {"standing_weights"}
    assert rules["version"].startswith("rules-")


def test_loading_refuses_bad_data(subtests):
    data = CUSTOM.to_dict()
    bad = {
        "missing key": {name: value for name, value in data.items() if name != "create_share"},
        "missing version": {name: value for name, value in data.items() if name != "version"},
        "unknown key": {**data, "delete_rate": 0.1},
        "value changed": {**data, "create_share": 0.5},
        "version edited": {**data, "version": DEFAULT_PARAMS.version},
        "label changed": {**data, "label": "base"},
        "standing knob added": {**data, "rule_count": [3, 4]},
    }
    for name, values in bad.items():
        with subtests.test(name), pytest.raises(ValueError):
            GeneratorParams.from_dict(values)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
