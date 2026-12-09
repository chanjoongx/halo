"""Scan a staged Hub folder for keys, tokens, emails, account ids and local paths, and write its upload manifest.

Every text file is read whole; a JSON or JSONL file and every string cell of a parquet file are walked value by value,
JSON inside a string included, so each hit is reported by file and field path, never by its value. A safetensors file
is scanned in its header only. A UUID is listed by field path for review, since run and policy ids are UUIDs too; it
counts as a finding only in a field named like an account, an environment, an organization or a key.

A finding a reader has judged harmless is listed in ``--accepted`` (a JSON list of ``pattern``, ``where``, ``count``,
``file_sha256`` and ``reason``); it is set apart only while that file's sha256 and that field's count of that pattern
are exactly as listed, so a changed file or one more hit counts as a finding again.

    python -m scripts.environments.hub.scan_hub_files --folder <staged repo folder> --manifest <json to write>         [--accepted <reviewed findings json>]
"""

import argparse
import collections
import gzip
import hashlib
import json
import os
import re
import struct
import zlib

import pyarrow.parquet as pq

PATTERNS = {
    "hf_token": r"\bhf_[A-Za-z0-9]{30,}",
    "openai_key": r"\bsk-[A-Za-z0-9_\-]{20,}",
    "openai_org_or_project": r"\b(?:org-[A-Za-z0-9]{20,}|proj_[A-Za-z0-9]{20,})",
    "modal_token": r"\b(?:ak|as|wk|ws)-[A-Za-z0-9]{20,}",
    "github_token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "aws_key": r"\bAKIA[0-9A-Z]{16}\b",
    "jwt": r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.",
    "bearer": r"(?i)\bbearer\s+[A-Za-z0-9._\-]{20,}",
    "key_assignment": r"(?i)\b(?:api[_-]?key|secret|token|password)[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,}",
    "local_path": r"(?i)(?:[a-z]:\\users\\|/home/|/users/)[a-z0-9_.\-]+",
    "email": r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
}
COMPILED = {name: re.compile(pattern) for name, pattern in PATTERNS.items()}
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
ACCOUNT_FIELD = re.compile(r"(?i)account|environment|org|tenant|workspace|api_?key|user_?id")
# Reserved names (RFC 2606 and RFC 6761) used by the generated worlds and the trial fixtures.
RESERVED_EMAIL = re.compile(
    r"(?i)@(?:[a-z0-9\-]+\.)*(?:example\.(?:com|org|net)|[a-z0-9\-]+\.(?:test|example|invalid))$"
)
TEXT_SUFFIXES = (
    ".md",
    ".py",
    ".txt",
    ".csv",
    ".yaml",
    ".yml",
    ".jinja",
    ".json",
    ".jsonl",
    ".cfg",
    ".toml",
    ".log",
    "",
)


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Scan:
    def __init__(self) -> None:
        self.findings = collections.Counter()
        self.where = collections.defaultdict(set)
        self.hits = collections.Counter()
        self.uuids = collections.Counter()
        self.reserved_emails = 0
        self.strings = 0

    def text(self, text: str, where: str) -> None:
        self.strings += 1
        for name, pattern in COMPILED.items():
            for match in pattern.finditer(text):
                if name == "email" and RESERVED_EMAIL.search(match.group(0)):
                    self.reserved_emails += 1
                    continue
                self.findings[name] += 1
                self.where[name].add(where)
                self.hits[(name, _field(where))] += 1
        for _ in UUID.finditer(text):
            self.uuids[where] += 1
            if ACCOUNT_FIELD.search(where.rsplit(":", 1)[-1]):
                self.findings["uuid_in_account_field"] += 1
                self.where["uuid_in_account_field"].add(where)
                self.hits[("uuid_in_account_field", _field(where))] += 1

    def value(self, value: object, where: str) -> None:
        """Walk a JSON value; a string that parses as a JSON object or list is walked too."""
        if isinstance(value, dict):
            for key, item in value.items():
                self.text(str(key), f"{where}.<key>")
                self.value(item, f"{where}.{key}")
        elif isinstance(value, list):
            for item in value:
                self.value(item, f"{where}[]")
        elif isinstance(value, str):
            stripped = value.strip()
            if stripped[:1] in "[{":
                try:
                    self.value(json.loads(stripped), where)
                    return
                except json.JSONDecodeError:
                    pass
            self.text(value, where)


def _field(where: str) -> str:
    """A field path without list positions, so one path names one field across rows."""
    return re.sub(r"\[\d+\]", "[]", where)


def png_text_chunks(data: bytes) -> list[tuple[str, str]]:
    """Every text chunk of a PNG file (tEXt, zTXt, iTXt) as (chunk type, "keyword: text"); the pixels carry no text."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG file")
    found, offset = [], 8
    while offset < len(data):
        (length,) = struct.unpack(">I", data[offset : offset + 4])
        kind = data[offset + 4 : offset + 8].decode("ascii")
        body = data[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if kind not in ("tEXt", "zTXt", "iTXt"):
            continue
        keyword, _, rest = body.partition(b"\0")
        if kind == "zTXt":
            rest = zlib.decompress(rest[1:])
        elif kind == "iTXt":
            compressed, rest = rest[0], rest[2:]
            _, _, rest = rest.partition(b"\0")  # language tag
            _, _, rest = rest.partition(b"\0")  # translated keyword
            rest = zlib.decompress(rest) if compressed else rest
        found.append((kind, f"{keyword.decode('latin-1')}: {rest.decode('utf-8', 'replace')}"))
    return found


def scan_file(scan: Scan, path: str, relative: str) -> str:
    if relative.endswith(".parquet"):
        table = pq.read_table(path)
        for column in table.column_names:
            for cell in table.column(column).to_pylist():
                scan.value(cell, f"{relative}:{column}")
        return "parquet"
    if relative.endswith(".safetensors"):
        with open(path, "rb") as handle:
            (size,) = struct.unpack("<Q", handle.read(8))
            scan.value(json.loads(handle.read(size)), f"{relative}:header")
        return "safetensors header"
    if relative.endswith(".png"):
        with open(path, "rb") as handle:
            for kind, text in png_text_chunks(handle.read()):
                scan.text(text, f"{relative}:{kind}")
        return "png text chunks"
    if relative.endswith(".json.gz"):
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            scan.value(json.load(handle), f"{relative}:")
        return "gzipped json"
    if relative.endswith(".jsonl"):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                scan.value(json.loads(line), f"{relative}:")
        return "jsonl"
    if relative.endswith(".json"):
        with open(path, encoding="utf-8") as handle:
            scan.value(json.load(handle), f"{relative}:")
        return "json"
    if os.path.splitext(relative)[1] in TEXT_SUFFIXES:
        with open(path, encoding="utf-8") as handle:
            scan.text(handle.read(), f"{relative}:text")
        return "text"
    raise SystemExit(f"{relative}: no scan for this file type")


def set_apart_accepted(scan: Scan, files: dict, accepted: list[dict]) -> list[dict]:
    """Move each accepted finding out of ``scan.findings`` when its file's sha256 and its field's count match the
    entry exactly; returns the entries with ``applied`` set, so the manifest shows which held."""
    out = []
    for entry in accepted:
        name, where = entry["pattern"], entry["where"]
        listed = files.get(where.split(":", 1)[0], {})
        applied = listed.get("sha256") == entry["file_sha256"] and scan.hits[(name, where)] == entry["count"]
        if applied:
            scan.findings[name] -= entry["count"]
            scan.hits[(name, where)] = 0
            if not scan.findings[name]:
                del scan.findings[name]
                scan.where.pop(name, None)
            else:
                scan.where[name] = {w for w in scan.where[name] if _field(w) != where}
        out.append({**entry, "applied": applied})
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", required=True, help="the staged folder to scan")
    parser.add_argument("--manifest", required=True, help="path of the upload manifest to write")
    parser.add_argument("--accepted", default="", help="JSON list of reviewed findings to set apart")
    args = parser.parse_args()
    scan, files, kinds = Scan(), {}, collections.Counter()
    for root, _, names in os.walk(args.folder):
        for name in sorted(names):
            path = os.path.join(root, name)
            relative = os.path.relpath(path, args.folder).replace(os.sep, "/")
            kinds[scan_file(scan, path, relative)] += 1
            files[relative] = {"bytes": os.path.getsize(path), "sha256": _sha256(path)}
    accepted = []
    if args.accepted:
        with open(args.accepted, encoding="utf-8") as handle:
            accepted = set_apart_accepted(scan, files, json.load(handle))
    uuid_fields = collections.Counter()
    for where, count in scan.uuids.items():
        uuid_fields[_field(where)] += count
    manifest = {
        "folder": args.folder,
        "files": dict(sorted(files.items())),
        "bytes": sum(f["bytes"] for f in files.values()),
        "scan": {
            "patterns": PATTERNS,
            "file_kinds": dict(kinds),
            "strings_scanned": scan.strings,
            "findings": sum(scan.findings.values()),
            "by_pattern": dict(scan.findings),
            "where": {name: sorted({_field(w) for w in places})[:20] for name, places in scan.where.items()},
            "accepted": accepted,
            "reserved_emails_allowed": scan.reserved_emails,
            "uuid_fields_for_review": dict(uuid_fields.most_common(30)),
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.manifest)), exist_ok=True)
    with open(args.manifest, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, indent=1)
        handle.write("\n")
    scanned = manifest["scan"]
    print(
        f"{os.path.basename(args.folder)}: {len(files)} files, {manifest['bytes']} bytes, "
        f"{scanned['strings_scanned']} strings, findings {scanned['findings']} {scanned['by_pattern']}, "
        f"reserved emails {scanned['reserved_emails_allowed']}, uuid fields {len(uuid_fields)}, "
        f"accepted {sum(e['count'] for e in accepted if e['applied'])} of {len(accepted)} entries applied "
        f"{sum(e['applied'] for e in accepted)}"
    )
    for name, places in scanned["where"].items():
        print(f"  {name}: {places[:5]}")


if __name__ == "__main__":
    main()
