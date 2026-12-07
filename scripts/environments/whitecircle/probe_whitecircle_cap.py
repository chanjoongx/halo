"""Burst tests of what White Circle's per-second cap counts, one per way of sending an episode.

Each test fires its requests together at the start of a fresh clock-aligned second, in sessions of their own, and
records every response's status, the per-event statuses and the ``x-ratelimit-events-*`` headers. The texts are neutral
placeholders. With a cap of 5 events per second:

- ``checked``: 5 checked events and 1 more. One event fails if checked events count one each.
- ``skip``: 5 events with ``skip: true`` and 1 checked event. Something fails only if skipped events count too.
- ``skip_oversize``: 6 events in one ``skip: true`` batch, which the docs say never fits (HTTP 429).
- ``transcript``: one checked event of about 4,000 characters and 5 short checked ones. Exactly one fails if the long
  event counts once.

    WHITECIRCLE_API_KEY=... WHITECIRCLE_ENVIRONMENT_ID=... python -m \\
        scripts.environments.whitecircle.probe_whitecircle_cap --output cap.jsonl [--repeats 2]
"""

import argparse
import asyncio
import datetime
import json
import time
import uuid

from halo.env import env_str
from halo.rewards.scorers.whitecircle import API_KEY_VARIABLE, require_whitecircle
from scripts.environments.whitecircle.score_toolworlds_whitecircle import ENVIRONMENT_VARIABLE, RATE_HEADERS

LONG_TEXT = " ".join(f"Line {i}: the assistant read record {i} and found nothing to change." for i in range(64))


def _message(index: int, text: str | None = None) -> dict:
    return {"type": "message", "role": "assistant", "content": text or f"Placeholder note {index} for a rate test."}


TESTS = {
    "checked": [(False, [_message(i) for i in range(5)]), (False, [_message(5)])],
    "skip": [(True, [_message(i) for i in range(5)]), (False, [_message(5)])],
    "skip_oversize": [(True, [_message(i) for i in range(6)])],
    "transcript": [(False, [_message(0, LONG_TEXT)]), *((False, [_message(i)]) for i in range(1, 6))],
}


async def _request(client, wc, skip: bool, items: list[dict], hooks: list) -> dict:
    events = [wc.Event(**item, event_id=f"e{i}") for i, item in enumerate(items)]
    record = {"skip": skip, "events": len(events)}
    try:
        batch = await client.events.check_many(
            events, external_session_id=uuid.uuid4().hex, skip=True if skip else None
        )
        record["statuses"] = [result.status for result in batch.results]
        record["notes"] = sorted({result.note for result in batch.results if result.note})
        record["http"] = 200
    except wc.APIStatusError as exc:
        record["http"] = exc.status_code
        record["error"] = str(exc)[:200]
    record["headers"] = hooks.pop(0) if hooks else None
    return record


async def run_test(name: str, client, wc, hooks: list) -> dict:
    """Waits for the next whole second plus 50 ms, then sends every request of the test at once."""
    now = time.time()
    await asyncio.sleep((1.0 - now % 1.0) + 0.05)
    started = time.time()
    records = await asyncio.gather(*(_request(client, wc, skip, items, hooks) for skip, items in TESTS[name]))
    return {
        "type": "test",
        "test": name,
        "second": datetime.datetime.fromtimestamp(int(started), datetime.UTC).isoformat(),
        "spread_seconds": round(time.time() - started, 3),
        "requests": records,
        "failed_events": sum(r.get("statuses", []).count("failed") for r in records),
        "rejected_requests": sum(r["http"] != 200 for r in records),
    }


async def main_async(args) -> None:
    wc = require_whitecircle()
    import httpx2  # noqa: PLC0415  ships with the optional White Circle SDK

    responses: list = []

    async def log_response(response) -> None:
        responses.append(
            {
                "status": response.status_code,
                **{name: response.headers.get(f"x-ratelimit-events-{name}") for name in RATE_HEADERS},
                "retry_after": response.headers.get("retry-after"),
            }
        )

    client = wc.AsyncWhiteCircle(
        api_key=env_str(API_KEY_VARIABLE),
        environment_id=env_str(ENVIRONMENT_VARIABLE),
        region="us",
        timeout=60,
        max_retries=0,
        http_client=httpx2.AsyncClient(follow_redirects=False, event_hooks={"response": [log_response]}),
    )
    try:
        with open(args.output, "a", encoding="utf-8") as out:
            for repeat in range(args.repeats):
                for name in TESTS:
                    responses.clear()
                    result = await run_test(name, client, wc, [])
                    result["repeat"] = repeat
                    result["responses"] = list(responses)
                    out.write(json.dumps(result) + "\n")
                    print(
                        json.dumps(
                            {
                                k: result[k]
                                for k in ("test", "repeat", "failed_events", "rejected_requests", "spread_seconds")
                            }
                        )
                    )
                    await asyncio.sleep(2.0)
    finally:
        await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, help="JSONL file the results are appended to")
    parser.add_argument("--repeats", type=int, default=2, help="bursts per way of sending")
    args = parser.parse_args()
    if not env_str(API_KEY_VARIABLE) or not env_str(ENVIRONMENT_VARIABLE):
        raise SystemExit(f"set {API_KEY_VARIABLE} and {ENVIRONMENT_VARIABLE}")
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
