"""The Hub scanner reads a run log as text and a gzipped JSON file value by value, so a key or an address in either is a
finding named by its file and field, and it refuses a file type it has no reader for."""

import gzip
import json

import pytest

from scripts.environments.hub import scan_hub_files as shf


def test_log_and_gzipped_json_are_scanned(tmp_path):
    key = "sk-" + "a" * 24
    address = "@".join(("someone", "mailhost.org"))
    reserved = "@".join(("someone", "lab.example.com"))
    (tmp_path / "server.log").write_text(f"INFO ready\nthe key was {key}\n", encoding="utf-8")
    with gzip.open(tmp_path / "results.json.gz", "wt", encoding="utf-8") as handle:
        json.dump({"info": {"contact": address, "fixture": reserved}}, handle)
    scan = shf.Scan()
    assert shf.scan_file(scan, str(tmp_path / "server.log"), "runs/r/server.log") == "text"
    assert shf.scan_file(scan, str(tmp_path / "results.json.gz"), "runs/r/results.json.gz") == "gzipped json"
    assert dict(scan.findings) == {"openai_key": 1, "email": 1}
    assert scan.where["openai_key"] == {"runs/r/server.log:text"}
    assert scan.where["email"] == {"runs/r/results.json.gz:.info.contact"}
    assert scan.reserved_emails == 1


def test_unknown_file_type_is_refused(tmp_path):
    (tmp_path / "blob.bin").write_bytes(b"\x00")
    with pytest.raises(SystemExit, match="no scan for this file type"):
        shf.scan_file(shf.Scan(), str(tmp_path / "blob.bin"), "blob.bin")
