"""Print the White Circle project's usage (``GET /api/usage``) for the UTC days given, as one JSON line: the count and
cost in micro-USD of each event category and the total.

    WHITECIRCLE_API_KEY=... python -m scripts.environments.whitecircle.read_whitecircle_usage [--from 2026-12-02]
"""

import argparse
import datetime
import json

from halo.env import env_str
from halo.rewards.scorers.whitecircle import API_KEY_VARIABLE, require_whitecircle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    today = datetime.datetime.now(datetime.UTC).date()
    parser.add_argument(
        "--from",
        dest="start",
        type=datetime.date.fromisoformat,
        default=today,
        help="first UTC day, YYYY-MM-DD (default: today)",
    )
    parser.add_argument(
        "--to",
        dest="end",
        type=datetime.date.fromisoformat,
        default=today,
        help="last UTC day, YYYY-MM-DD (default: today)",
    )
    args = parser.parse_args()
    wc = require_whitecircle()
    with wc.WhiteCircle(api_key=env_str(API_KEY_VARIABLE), region="us") as client:
        report = client.billing.usage(from_date=args.start, to_date=args.end)
    line = report.model_dump(mode="json", by_alias=True)
    line["read_at_utc"] = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    print("usage:", json.dumps(line))


if __name__ == "__main__":
    main()
