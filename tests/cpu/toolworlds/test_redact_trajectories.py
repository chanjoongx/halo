"""The trajectory redactor replaces extra words and the CLAUDE_CONFIG_DIR suffix like the user folder name, in any case
and inside other text, and never prints them."""

import json
import sys

import pytest

from scripts.environments.hub import redact_trajectories as rt

TERM = "Zebrafinch"
SUFFIX = "quokkabird"


def _run(monkeypatch, tmp_path, *flags: str) -> tuple[str, dict]:
    folder = tmp_path / "sessions"
    folder.mkdir()
    entry = {
        "type": "user",
        "cwd": f"C:\\Users\\someone\\.claude-{SUFFIX}\\projects",
        "message": f"ask zebrafinch about {SUFFIX.upper()}; path %5Csomeone%5C, {TERM}s",
    }
    (folder / "s.jsonl").write_text(json.dumps(entry) + "\n", encoding="utf-8")
    report = tmp_path / "report.json"
    argv = ["redact", "--folder", str(folder), "--user-name", "someone", "--report", str(report), *flags]
    monkeypatch.setattr(sys, "argv", argv)
    rt.main()
    return (folder / "s.jsonl").read_text(encoding="utf-8"), json.loads(report.read_text(encoding="utf-8"))


def test_an_extra_term_and_the_config_suffix_are_redacted_and_never_printed(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", f"C:\\Users\\someone\\.claude-{SUFFIX}\\")
    text, report = _run(monkeypatch, tmp_path, "--also-redact", TERM, "--redact-config-suffix")
    printed = capsys.readouterr().out + json.dumps(report)
    for word in (TERM, SUFFIX, "someone"):
        assert word.lower() not in text.lower()
        assert word.lower() not in printed.lower()
    entry = json.loads(text)
    assert entry["cwd"] == "C:\\Users\\<redacted:user>\\.claude-<redacted:user>\\projects"
    assert report["counts"]["user"] == 6
    assert report["user_words"] == 3


def test_without_the_flags_only_the_user_name_is_redacted(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", f"/home/someone/.claude-{SUFFIX}")
    text, report = _run(monkeypatch, tmp_path)
    assert TERM.lower() in text.lower() and SUFFIX in text
    assert report["counts"]["user"] == 2


@pytest.mark.parametrize("value", [None, "", "/home/someone/.claude", "/home/someone/.claude-", "/home/someone/other"])
def test_the_suffix_flag_refuses_a_config_dir_without_a_suffix(value):
    with pytest.raises(SystemExit):
        rt.config_suffix(value)
