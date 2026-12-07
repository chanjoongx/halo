"""Play the demo's live tasks with both models straight against the Modal endpoint, as the Space's Modal backend does
(the same task, sampling seed, request and episode loop), and print the records after the marker ``RECORDS``. Modal's
proxy token comes from ``DEMO_PROXY_TOKEN`` ("<Modal-Key>.<Modal-Secret>").

    python -m scripts.environments.hub.play_live_modal --endpoint <url> --runs '[["hotel", "open", 101]]'
"""

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from toolworlds.chat_episode import episode_seed, live_row, play
from toolworlds.rows import task_from_row

MODELS = {"base": "base", "released": "policy"}
WARM_LIMIT_SECONDS = 900


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--endpoint", required=True, help="the Modal endpoint's root URL, without /v1")
    parser.add_argument("--runs", required=True, help="JSON list of [skin, kind, offset]")
    args = parser.parse_args()
    key, _, secret = os.environ["DEMO_PROXY_TOKEN"].partition(".")
    headers = {"Modal-Key": key, "Modal-Secret": secret}

    began = time.monotonic()
    while True:
        try:
            if httpx.get(f"{args.endpoint}/v1/models", headers=headers, timeout=200).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        if time.monotonic() - began > WARM_LIMIT_SECONDS:
            raise SystemExit(f"the endpoint did not answer within {WARM_LIMIT_SECONDS} s")
        time.sleep(3)
    cold_start_s = round(time.monotonic() - began, 1)
    sys.stderr.write(f"server answered after {cold_start_s} s\n")

    def send(body: dict) -> dict:
        reply = httpx.post(f"{args.endpoint}/v1/chat/completions", json=body, headers=headers, timeout=600)
        reply.raise_for_status()
        return reply.json()

    records = []
    for skin, kind, offset in json.loads(args.runs):
        row = live_row(skin, None if kind == "drawn from the seed" else kind, int(offset))
        seed = episode_seed(0, row["id"], 0)

        def run_one(served: str, row: dict = row, seed: int = seed) -> dict:
            _, world, task = task_from_row(row)
            return play(world, task, send, served, seed)

        started = time.monotonic()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = {name: pool.submit(run_one, served) for name, served in MODELS.items()}
            results = {name: future.result() for name, future in futures.items()}
        fields = ("ended", "finish_status", "verdict", "turns", "messages")
        records.append(
            {
                "run": [skin, kind, offset],
                "task_id": row["id"],
                "kind": row["kind"],
                "sampling_seed": seed,
                "backend": "modal",
                "play_seconds": round(time.monotonic() - started, 1),
                "models": {name: {field: result[field] for field in fields} for name, result in results.items()},
            }
        )
        sys.stderr.write(f"{row['id']} {row['kind']}: {records[-1]['play_seconds']} s\n")
    sys.stdout.write("RECORDS" + json.dumps({"cold_start_s": cold_start_s, "runs": records}, ensure_ascii=False))


if __name__ == "__main__":
    main()
