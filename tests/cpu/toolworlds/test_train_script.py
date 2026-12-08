"""competition/train.sh starts the server with the released run's flags and images, trains on the published row file
at the recipe's path, and its OpenRouter recipe differs from the trained one only in the judge's model name and
endpoint."""

import json
import re
import shlex
from pathlib import Path

import pytest
import yaml

from scripts.environments.training import hf_jobs_toolworlds as hf

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = (ROOT / "competition" / "train.sh").read_text(encoding="utf-8")


def _value(name: str) -> str:
    return re.search(rf"^{name}=(\S+)", SCRIPT, re.M).group(1)


def _config(name: str) -> dict:
    return yaml.safe_load((ROOT / "competition" / "configs" / name).read_text(encoding="utf-8"))


def test_the_server_flags_and_images_are_the_released_runs():
    block = re.search(r"^VLLM_ARGS=\((.*?)^\)", SCRIPT, re.M | re.S).group(1)
    flags = shlex.split(block.replace('"${PORT:-8000}"', "8000"), comments=True)
    assert ["vllm", "serve", _value("MODEL"), *flags] == hf.VLLM_SERVE
    assert (_value("VLLM_IMAGE"), _value("HOPPER_IMAGE")) == (hf.VLLM_IMAGE, hf.TRAINER_IMAGE)
    assert _value("BLACKWELL_IMAGE") == hf.TRAINER_IMAGE.replace(":hopper-", ":blackwell-")


def test_the_rows_are_the_released_file_at_the_recipes_path():
    manifest = json.loads(
        (ROOT / "competition" / "hub" / "toolworlds-train" / "manifest.json").read_text(encoding="utf-8")
    )
    assert _value("ROWS_REPO") == "chanjoongx/toolworlds-train"
    assert _value("ROWS_SHA256") == manifest["files"]["data/train.jsonl"]["sha256"]
    assert _config("08-m.yaml")["dataset"] == [_value("ROWS")]
    assert _value("SEED") == str(_config("08-m.yaml")["seed"])


def test_the_openrouter_recipe_differs_only_in_the_judges_route():
    trained, routed = _config("08-m.yaml"), _config("08-m-openrouter.yaml")
    trained_judge, routed_judge = trained["rewards"][1], routed["rewards"][1]
    assert (trained_judge["model"], trained_judge["base_url"]) == ("gpt-6.1-terra", "https://api.openai.com/v1")
    assert (routed_judge["model"], routed_judge["base_url"]) == (
        "openai/gpt-6.1-terra",
        "https://openrouter.ai/api/v1",
    )
    for judge in (trained_judge, routed_judge):
        del judge["model"], judge["base_url"]
    assert routed == trained


def test_the_server_container_gives_the_images_entrypoint_the_model_and_flags_only():
    """The vLLM image's ENTRYPOINT is ``vllm serve``: a ``vllm serve`` after the image would run ``vllm serve vllm
    serve <model>``, which vLLM's argument parser refuses before any load."""
    assert re.search(r'^ENTRYPOINT \["vllm", "serve"\]$', (ROOT / "Dockerfile.vllm").read_text(encoding="utf-8"), re.M)
    server_run = re.search(r"server=\$\(docker run -d (.*?)\)$", SCRIPT, re.M | re.S).group(1)
    assert server_run.split('"$VLLM_IMAGE"', 1)[1].split() == ['"$MODEL"', '"${VLLM_ARGS[@]}"']


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
