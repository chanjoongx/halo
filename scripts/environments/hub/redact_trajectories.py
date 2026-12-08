"""Redact a copy of Claude Code session logs in place before they are published; print what was replaced, by class.

Each ``.jsonl`` line is parsed, every string in it (keys included, thinking-block signatures left out) is redacted, and
the line is written back in Claude Code's own compact form; a line with nothing to replace keeps its bytes. Other files
are redacted as text, a ``.json`` file as JSON. Each hit becomes a fixed tag, so the JSON stays valid: the values of an
env file's keys (``<redacted:secret>``; read here and never printed), token-shaped strings (``<redacted:token>``), Modal
token ids and secrets (``<redacted:modal-token>``), email addresses outside the reserved test domains
(``<redacted:email>``), the account and organization ids Claude Code writes into its own entries and those values
anywhere else (``<redacted:account-id>``), and the machine's user folder name, wherever it occurs (``<redacted:user>``).
Words given with ``--also-redact``, and with ``--redact-config-suffix`` the word after ``.claude-`` in the folder name
of ``CLAUDE_CONFIG_DIR``, are replaced the same way as the user folder name. Only counts are printed.

    python -m scripts.environments.hub.redact_trajectories --folder <copy of the sessions> --env-file <.env> \\
        --user-name <user folder name> [--also-redact <word> ...] [--redact-config-suffix] --report <counts.json>
"""

import argparse
import collections
import json
import os
import re
from pathlib import PurePath

from scripts.environments.hub.scan_hub_files import PATTERNS, RESERVED_EMAIL

# An env value shorter than this, or holding a space, is a setting rather than a key, and is left alone.
MIN_SECRET_LENGTH = 16
TOKEN_PATTERNS = (
    "hf_token",
    "openai_key",
    "openai_org_or_project",
    "github_token",
    "aws_key",
    "jwt",
    "bearer",
)
# Modal token ids and secrets, short forms included (the CLI prints an id cut to a few characters).
MODAL_TOKEN = re.compile(r"\b(?:ak|as|wk|ws)-[A-Za-z0-9]{8,}")
# A local part may start right after a JSON escape of a nested text (\n, \r, \t), never on the escape's own letter. It
# starts and ends with a letter or digit, and no name character or call follows the domain, so a decorator in a diff
# or a numbered listing (+@app.function(, 12-@app.local_entrypoint) is not an address.
EMAIL = re.compile(
    r"(?:(?<=\\[nrt])|(?<![A-Za-z0-9._%+\-\\]))"
    r"[A-Za-z0-9](?:[A-Za-z0-9._%+\-]*[A-Za-z0-9])?@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}(?![\w(\-])"
)
# Where Claude Code itself writes account and organization ids: (entry type, path of keys; "[]" walks a list).
ACCOUNT_FIELDS = (
    ("session-owner", ("accountUuid",)),
    ("session-owner", ("organizationUuid",)),
    ("api-request", ("account",)),
    ("attachment", ("attachment", "organizationUuid")),
    ("system", ("compactMetadata", "preCompactOrganizations", "[]")),
)
SIGNATURE_KEY = "signature"
CONFIG_DIR_PREFIX = ".claude-"
TAGS = {
    "secret": "<redacted:secret>",
    "account_id": "<redacted:account-id>",
    "modal_token": "<redacted:modal-token>",
    "token": "<redacted:token>",
    "email": "<redacted:email>",
    "user": "<redacted:user>",
}


def read_env_values(path: str) -> dict[str, str]:
    """The env file's values that look like keys, by name: an address (``http...``) is a setting, not a key."""
    values = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            name, sep, value = line.strip().partition("=")
            value = value.strip().strip('"').strip("'")
            if not sep or name.startswith("#") or len(value) < MIN_SECRET_LENGTH or " " in value:
                continue
            if not value.startswith("http"):
                values[name.strip()] = value
    return values


def _field_values(entry: dict, path: tuple[str, ...]) -> list[str]:
    node: list = [entry]
    for key in path:
        if key == "[]":
            node = [item for value in node if isinstance(value, list) for item in value]
        else:
            node = [value[key] for value in node if isinstance(value, dict) and key in value]
    return [value for value in node if isinstance(value, str) and value]


def account_values(folder: str) -> set[str]:
    """Every account or organization id that Claude Code wrote into an entry of a session file under ``folder``."""
    found = set()
    for path in _files(folder):
        if not path.endswith(".jsonl"):
            continue
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                entry = json.loads(line)
                for kind, fields in ACCOUNT_FIELDS:
                    if entry.get("type") == kind:
                        found.update(_field_values(entry, fields))
    return found


def _files(folder: str) -> list[str]:
    return sorted(os.path.join(root, name) for root, _, names in os.walk(folder) for name in names)


class Redactor:
    def __init__(
        self, secrets: dict[str, str], accounts: set[str], user_name: str, also: tuple[str, ...] = ()
    ) -> None:
        # Longest first, so a value that contains another is replaced whole.
        self.secrets = sorted(secrets.items(), key=lambda item: -len(item[1]))
        self.accounts = sorted(accounts, key=len, reverse=True)
        # Anywhere, in any case: a word boundary misses it in a URL-encoded path (%5C<name>%5C) or a pattern (\b<name>).
        words = sorted({user_name, *also} - {""}, key=len, reverse=True)
        self.user = re.compile("|".join(re.escape(word) for word in words), re.IGNORECASE)
        self.tokens = [re.compile(PATTERNS[name]) for name in TOKEN_PATTERNS]
        self.counts = collections.Counter()
        self.secret_names = collections.Counter()

    def text(self, value: str) -> str:
        for name, secret in self.secrets:
            if secret in value:
                self.secret_names[name] += value.count(secret)
                self.counts["secret"] += value.count(secret)
                value = value.replace(secret, TAGS["secret"])
        for account in self.accounts:
            if account in value:
                self.counts["account_id"] += value.count(account)
                value = value.replace(account, TAGS["account_id"])
        value = self._sub("modal_token", MODAL_TOKEN, value)
        for pattern in self.tokens:
            value = self._sub("token", pattern, value)
        value = EMAIL.sub(self._email, value)
        return self._sub("user", self.user, value)

    def _sub(self, kind: str, pattern: re.Pattern, value: str) -> str:
        value, count = pattern.subn(TAGS[kind], value)
        self.counts[kind] += count
        return value

    def _email(self, match: re.Match) -> str:
        if RESERVED_EMAIL.search(match.group(0)):
            self.counts["reserved_email_kept"] += 1
            return match.group(0)
        self.counts["email"] += 1
        return TAGS["email"]

    def value(self, value: object) -> object:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.value(item) for item in value]
        if isinstance(value, dict):
            # A thinking block's signature is opaque base64 from the API, where any short name can occur by chance.
            return {self.text(key): item if key == SIGNATURE_KEY else self.value(item) for key, item in value.items()}
        return value


def config_suffix(config_dir: str | None) -> str:
    """The word after ``.claude-`` in the last folder name of ``config_dir``; raises when there is none."""
    name = PurePath((config_dir or "").replace("\\", "/").rstrip("/")).name
    if not name.startswith(CONFIG_DIR_PREFIX) or len(name) == len(CONFIG_DIR_PREFIX):
        raise SystemExit(
            "--redact-config-suffix: CLAUDE_CONFIG_DIR is unset or its folder is not named .claude-<word>"
        )
    return name[len(CONFIG_DIR_PREFIX) :]


def _dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def redact_file(redactor: Redactor, path: str) -> tuple[int, int]:
    """Redact ``path`` in place; returns (lines or documents, how many changed)."""
    with open(path, encoding="utf-8", newline="") as handle:
        original = handle.read()
    if path.endswith(".jsonl"):
        lines = original.split("\n")
        changed = 0
        for index, line in enumerate(lines):
            if not line.strip():
                continue
            entry = json.loads(line)
            redacted = _dump(redactor.value(entry))
            if redacted != _dump(entry):
                lines[index] = redacted
                changed += 1
        text, units = "\n".join(lines), sum(1 for line in lines if line.strip())
    elif path.endswith(".json"):
        document = json.loads(original)
        redacted = redactor.value(document)
        changed = int(redacted != document)
        text = json.dumps(redacted, ensure_ascii=False) if changed else original
        units = 1
    else:
        text = redactor.text(original)
        units, changed = 1, int(text != original)
    if text != original:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    return units, changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", required=True, help="the copy to redact in place")
    parser.add_argument("--env-file", default=None, help="a .env whose key values are replaced; never printed")
    parser.add_argument("--user-name", required=True, help="the user folder name of the machine the logs come from")
    parser.add_argument(
        "--also-redact", action="append", default=[], metavar="TERM", help="another word to replace like the user name"
    )
    parser.add_argument(
        "--redact-config-suffix",
        action="store_true",
        help="also replace the word after .claude- in the folder name of CLAUDE_CONFIG_DIR; never printed",
    )
    parser.add_argument("--report", required=True, help="counts as JSON")
    args = parser.parse_args()
    secrets = read_env_values(args.env_file) if args.env_file else {}
    also = list(args.also_redact)
    if args.redact_config_suffix:
        also.append(config_suffix(os.environ.get("CLAUDE_CONFIG_DIR")))
    redactor = Redactor(secrets, account_values(args.folder), args.user_name, tuple(also))
    per_file = {}
    for path in _files(args.folder):
        before = redactor.counts.copy()
        units, changed = redact_file(redactor, path)
        relative = os.path.relpath(path, args.folder).replace(os.sep, "/")
        per_file[relative] = {"units": units, "changed": changed, **(redactor.counts - before)}
    report = {
        "env_names_read": sorted(secrets),
        "env_names_found": dict(redactor.secret_names),
        "account_values": len(redactor.accounts),
        "user_words": len({args.user_name, *also} - {""}),
        "counts": dict(redactor.counts),
        "files": per_file,
    }
    with open(args.report, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=1)
        handle.write("\n")
    print(f"{len(per_file)} files; env names read {len(secrets)}, found {dict(redactor.secret_names)}")
    print(f"account and organization values: {len(redactor.accounts)}; replaced: {dict(redactor.counts)}")


if __name__ == "__main__":
    main()
