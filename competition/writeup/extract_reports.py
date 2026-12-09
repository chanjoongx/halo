"""Copy named sections of the stage reports, verbatim, into ``report-extracts.md`` beside this file.

The stage reports live outside this repository (in the work folder of the sessions that made the entry). The writeup
quotes a few of their sections: the spend of each stage, the audit calibration that chose the judge over White
Circle, and the verdicts of H1 and H2. Each section is copied from its heading to the next heading of the same or a
higher level, with the report's file name above it.

    python -X utf8 competition/writeup/extract_reports.py <reports folder>
"""

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).parent
SECTIONS = (
    ("04c-audit-calibration.md", "## Step 8: recommendation for arm M"),
    ("04c-audit-calibration.md", "## Spend of prompt 04c"),
    ("05-on-policy-smoke.md", "## Cost by platform"),
    ("06-claims-grade-and-pilot-readiness.md", "## Spend of prompt 06"),
    ("07-pilots-and-audited-grade.md", "## H1 and H2"),
    ("07-pilots-and-audited-grade.md", "## Spend of prompt 07"),
    ("08-main-arms.md", "## Spend of prompt 08"),
    ("09-general-check.md", "## Runs and cost"),
    ("09b-second-seeds.md", "## Spend of 09b"),
    ("10-tau2-audit-trial.md", "## Spend"),
    ("10b-standing-rules.md", "## Cost per platform, against each line"),
    ("11-cards-and-demo.md", "## Cost per platform (this stage)"),
    ("11-cards-and-demo.md", "## Cost per platform (11b)"),
    ("13b-night.md", "## Cost per platform"),
    ("13c-modal-docker.md", "## Cost per platform"),
    ("13e-full-run-command.md", "## Cost per platform"),
    ("13f-rule-guard.md", "## Cost against the lines"),
    ("14a-rules-night.md", "## Cost per platform"),
)


def _level(line: str) -> int:
    return len(line) - len(line.lstrip("#")) if line.startswith("#") else 0


def section(text: str, heading: str) -> str:
    """The lines from the first line starting with ``heading`` to the next heading of the same or a higher level."""
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(heading)]
    if len(starts) != 1:
        raise SystemExit(f"{heading!r}: {len(starts)} matching headings, expected 1")
    start = starts[0]
    level = _level(lines[start])
    end = next((i for i in range(start + 1, len(lines)) if 0 < _level(lines[i]) <= level), len(lines))
    return "\n".join(lines[start:end]).rstrip()


def main(reports: str) -> None:
    out = [
        "# Extracts from the stage reports",
        "",
        "Copied verbatim by `extract_reports.py`; the headings are demoted by one level. Each block names its report "
        "and the sha256 of the report file it was copied from.",
    ]
    for name, heading in SECTIONS:
        path = Path(reports) / name
        text = path.read_text(encoding="utf-8")
        body = section(text, heading)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        out += [
            "",
            f"## `{name}` (sha256 {digest})",
            "",
            "\n".join("#" + line if line.startswith("#") else line for line in body.splitlines()),
        ]
    (HERE / "report-extracts.md").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    sys.stdout.write(f"{len(SECTIONS)} sections written\n")


if __name__ == "__main__":
    main(sys.argv[1])
