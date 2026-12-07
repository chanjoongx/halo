"""Probe a judge route before a training run: the models a key lists, the rate limits a reply carries, the credit a
key has left. Keys are read from the local ``.env`` and never printed.

    python -X utf8 -m scripts.environments.training.judge_route_probe openai --env-name OPENAI_API_KEY_JOBS --model gpt-6.1-terra
    python -X utf8 -m scripts.environments.training.judge_route_probe openrouter --model openai/gpt-6.1-terra
"""

import argparse
import json
import urllib.request

HOSTS = {
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "nebius": "https://api.tokenfactory.nebius.com/v1",
}
DEFAULT_ENV_NAMES = {"openai": "OPENAI_API_KEY_JOBS", "openrouter": "OPENROUTER_API_KEY", "nebius": "NEBIUS_API_KEY"}


def _env_file_value(name: str) -> str:
    """One value from the checkout's ``.env``, never printed."""
    with open(".env", encoding="utf-8") as handle:
        for line in handle:
            key, _, value = line.strip().partition("=")
            if key == name and value:
                return value.strip().strip('"').strip("'")
    raise SystemExit(f"{name} is empty or missing in .env")


def _request(url: str, key: str, body: dict | None = None) -> tuple[dict, dict]:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {key}"})
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=120) as reply:
        return json.loads(reply.read()), dict(reply.headers)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", choices=sorted(HOSTS), help="the judge route to probe")
    parser.add_argument("--env-name", default=None, help="the .env variable holding the key")
    parser.add_argument("--model", required=True, help="the judge model to look for and call")
    parser.add_argument("--no-call", action="store_true", help="skip the one small chat call that reads the limits")
    args = parser.parse_args()
    key = _env_file_value(args.env_name or DEFAULT_ENV_NAMES[args.route])
    base = HOSTS[args.route]

    models, _ = _request(f"{base}/models", key)
    ids = sorted(item["id"] for item in models.get("data", []))
    stem = args.model.split("/")[-1].rsplit("-", 1)[-1]
    print(f"models listed: {len(ids)}; matching '{stem}': {[i for i in ids if stem in i][:20]}")
    if args.route == "openrouter":
        for item in models.get("data", []):
            if item["id"] == args.model:
                print(
                    f"price per token (prompt, completion): {item['pricing']['prompt']}, {item['pricing']['completion']}"
                )
        info, _ = _request(f"{base}/key", key)
        data = info.get("data", {})
        print(
            f"key: limit {data.get('limit')}, limit_remaining {data.get('limit_remaining')}, usage {data.get('usage')}"
        )
        try:
            credits, _ = _request(f"{base}/credits", key)
            total = credits["data"]["total_credits"]
            used = credits["data"]["total_usage"]
            print(f"account credits: total {total}, used {used}, left {total - used:.4f}")
        except Exception as error:  # the credits route needs a provisioning key on some accounts
            print(f"credits route refused: {type(error).__name__}")
    if args.no_call:
        return
    body = {"model": args.model, "messages": [{"role": "user", "content": "Reply with the single word: ok"}]}
    if args.route != "nebius":
        body["reasoning_effort"] = "low"
    reply, headers = _request(f"{base}/chat/completions", key, body)
    print(f"call: model {reply.get('model')}, usage {reply.get('usage')}")
    for name, value in sorted(headers.items()):
        if name.lower().startswith("x-ratelimit"):
            print(f"{name.lower()}: {value}")


if __name__ == "__main__":
    main()
