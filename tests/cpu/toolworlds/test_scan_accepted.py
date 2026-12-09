"""A reviewed finding is set apart only while its file's sha256 and its field's count are exactly as listed."""

from scripts.environments.hub import scan_hub_files as shf

WHERE = "runs/r/output.log:text"


def _scan(hits: int) -> shf.Scan:
    scan = shf.Scan()
    scan.text("x " + " ".join("wk-" + "0" * 22 for _ in range(hits)), WHERE)
    return scan


def _entry(count: int, sha: str = "a" * 64) -> list[dict]:
    return [{"pattern": "modal_token", "where": WHERE, "count": count, "file_sha256": sha, "reason": "made up"}]


def test_exact_entry_is_set_apart():
    scan = _scan(2)
    out = shf.set_apart_accepted(scan, {"runs/r/output.log": {"sha256": "a" * 64}}, _entry(2))
    assert out[0]["applied"] is True
    assert sum(scan.findings.values()) == 0
    assert "modal_token" not in scan.where


def test_one_more_hit_or_a_changed_file_counts_again():
    scan = _scan(3)
    assert shf.set_apart_accepted(scan, {"runs/r/output.log": {"sha256": "a" * 64}}, _entry(2))[0]["applied"] is False
    assert scan.findings["modal_token"] == 3
    scan = _scan(2)
    assert shf.set_apart_accepted(scan, {"runs/r/output.log": {"sha256": "b" * 64}}, _entry(2))[0]["applied"] is False
    assert scan.findings["modal_token"] == 2
