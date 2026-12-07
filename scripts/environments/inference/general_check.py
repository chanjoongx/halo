"""The general check: instruction following (IFEval), knowledge (MMLU), math (GSM8K) and tool use (BFCL) for the base
model and the trained adapters, all served by one vLLM server. ``competition/general_check/items.json`` fixes the
models, items, generation settings and seeds. This module fills that file's MMLU sample, runs the parts that have no
tool of their own (the MMLU rows that Halo's ``exam_qa`` reads, the GSM8K client), and tables the results with paired
bootstrap intervals over items. ``general_check_client.sh`` and ``general_check_server.sh`` are the two jobs.

    python -X utf8 -m scripts.environments.inference.general_check items
    python -m scripts.environments.inference.general_check verify-datasets
    python -m scripts.environments.inference.general_check mmlu-rows --out /tmp/gc/mmlu.jsonl
    python -m scripts.environments.inference.general_check gsm8k --base_url <url>/v1 --model m42 --out <file>
    python -m scripts.environments.inference.general_check wait-server --base_url <url>/v1 --seconds 1800
    python -m scripts.environments.inference.general_check mock-server --port 8000
    python -X utf8 -m scripts.environments.inference.general_check table <results dir> --out <dir>
"""

import argparse
import glob
import hashlib
import http.server
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from openai import OpenAI
from tokenizers import Tokenizer

from scripts.cli_arguments import add_openai_endpoint_args

ITEMS = "competition/general_check/items.json"
# The letter a reply's answer statement names ("Answer: **C**", "The answer is (B)", "Correct choice is: D. 0,4"),
# not a choice discussed on the way ("option D fails"); the last statement is the final answer. Lowercase letters are words.
MMLU_ANSWER = re.compile(
    r"(?i:\banswer\b|\b(?:correct|right|best)\s+(?:choice|option)\b)(?:\s*(?:is|:))?[\s:*(\[]*([A-J])(?![A-Za-z0-9])"
)
# bfcl-eval asks for at most this many tokens (its OSS handler: min(4096, context left)).
BFCL_MAX_TOKENS = 4096
CUT_MARGIN = 8
# The mock server's replies: a chat answer every parser reads (a letter and a boxed number), and a BFCL tool call.
MOCK_CHAT = "The answer is (A).\n\\boxed{18}"
MOCK_COMPLETION = '<tool_call>\n{"name": "mock_function", "arguments": {}}\n</tool_call>'


def _read_items(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _hub_file(spec: dict) -> str:
    """The benchmark's data file at its pinned revision, from the Hub cache."""
    return hf_hub_download(spec["dataset"], spec["file"], repo_type="dataset", revision=spec["revision"])


def _parquet_rows(spec: dict) -> list[dict]:
    return pq.read_table(_hub_file(spec)).to_pylist()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _mmlu_allocation(sizes: dict[str, int], total: int) -> dict[str, int]:
    """Items per subject in proportion to its size, by largest remainder (ties broken by subject name)."""
    whole = sum(sizes.values())
    quotas = {s: total * n / whole for s, n in sizes.items()}
    counts = {s: int(q) for s, q in quotas.items()}
    left = total - sum(counts.values())
    for subject in sorted(quotas, key=lambda s: (-(quotas[s] - counts[s]), s))[:left]:
        counts[subject] += 1
    return counts


def cmd_items(args: argparse.Namespace) -> None:
    """Fill the MMLU sample of the items file: stratified by subject, proportional, one seeded generator over the
    subjects in name order. Refuses to replace a different sample already in the file."""
    items = _read_items(args.items)
    spec = items["mmlu"]
    rows = _parquet_rows(spec)
    by_subject: dict[str, list[int]] = {}
    for index, row in enumerate(rows):
        by_subject.setdefault(row["subject"], []).append(index)
    counts = _mmlu_allocation({s: len(v) for s, v in by_subject.items()}, spec["items"])
    rng = random.Random(spec["seed"])
    indices = sorted(i for s in sorted(by_subject) for i in rng.sample(by_subject[s], counts[s]))
    digest = _sha256_text(json.dumps(indices))
    if spec.get("indices") and spec["indices"] != indices:
        raise SystemExit("the items file holds a different MMLU sample: it is fixed, so it is not replaced")
    spec.update(
        rows_in_split=len(rows),
        subjects=len(by_subject),
        per_subject=dict(sorted(counts.items())),
        indices_sha256=digest,
        indices=indices,
    )
    text = json.dumps(items, indent=2)
    # One line for the index list keeps the file short.
    text = re.sub(r'"indices": \[[^\]]*\]', '"indices": ' + json.dumps(indices), text)
    with open(args.items, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text + "\n")
    print(f"mmlu: {len(indices)} of {len(rows)} rows, {len(by_subject)} subjects, sha256 {digest[:16]}")


def cmd_verify_datasets(args: argparse.Namespace) -> None:
    """Each data file at its pinned revision, and IFEval's at the Hub's current revision too, which lm-eval loads:
    a change there stops the run."""
    items = _read_items(args.items)
    for name in ("ifeval", "gsm8k", "mmlu"):
        with open(_hub_file(items[name]), "rb") as handle:
            print(
                f"{name}: {items[name]['dataset']}@{items[name]['revision'][:12]} {items[name]['file']} "
                f"sha256 {hashlib.sha256(handle.read()).hexdigest()[:16]}"
            )
    spec = items["ifeval"]
    pinned, current = _hub_file(spec), hf_hub_download(spec["dataset"], spec["file"], repo_type="dataset")
    with open(pinned, "rb") as a, open(current, "rb") as b:
        if a.read() != b.read():
            raise SystemExit(
                f"{spec['dataset']} changed after revision {spec['revision']}: lm-eval would read the new one"
            )
    print("ifeval: the Hub's current file equals the pinned one")
    indices = items["mmlu"]["indices"]
    if len(indices) != items["mmlu"]["items"] or _sha256_text(json.dumps(indices)) != items["mmlu"]["indices_sha256"]:
        raise SystemExit("the MMLU index list does not match its count or sha256")


def cmd_mmlu_rows(args: argparse.Namespace) -> None:
    """The fixed MMLU items as rows for Halo's ``exam_qa``: question, choices, the answer's 0-based index, subject."""
    spec = _read_items(args.items)["mmlu"]
    rows = _parquet_rows(spec)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        for index in spec["indices"]:
            row = rows[index]
            record = {"id": f"mmlu-{index}", "subject": row["subject"], "question": row["question"]}
            record.update(choices=list(row["choices"]), answer=int(row["answer"]))
            handle.write(json.dumps(record) + "\n")
    print(f"mmlu rows: {len(spec['indices'])} in {args.out}")


def _last_boxed(text: str) -> str | None:
    start = text.rfind("\\boxed{")
    if start < 0:
        return None
    depth, i = 1, start + len("\\boxed{")
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return text[i:j]
    return None


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _last_number(text: str) -> str | None:
    found = _NUMBER.findall(re.sub(r"(?<=\d),(?=\d{3})", "", text))
    return found[-1] if found else None


def extract_final_number(text: str) -> tuple[str | None, str]:
    """The answer a GSM8K reply gives: the last number inside its last ``\\boxed{}``, else its last number."""
    boxed = _last_boxed(text)
    if boxed is not None and _last_number(boxed) is not None:
        return _last_number(boxed), "boxed"
    number = _last_number(text)
    return number, "last_number" if number is not None else "none"


def _gsm8k_gold(answer: str) -> str:
    return answer.split("####")[-1].strip().replace(",", "")


def _same_number(predicted: str | None, gold: str) -> bool:
    return predicted is not None and abs(float(predicted) - float(gold)) < 1e-6


def cmd_gsm8k(args: argparse.Namespace) -> None:
    """Every GSM8K test item through the server's chat endpoint (the model's own template), greedy; one record per
    item with the reply, the number read from it and whether it equals the reference's final number."""
    items = _read_items(args.items)
    spec, gen = items["gsm8k"], items["generation"]
    rows = _parquet_rows(spec)[: args.limit or None]
    client = OpenAI(base_url=args.base_url, api_key=args.api_key, timeout=gen["request_timeout"], max_retries=3)

    def one(indexed: tuple[int, dict]) -> dict:
        index, row = indexed
        reply = client.chat.completions.create(
            model=args.model,
            messages=[{"role": "user", "content": row["question"] + spec["prompt_suffix"]}],
            temperature=gen["temperature"],
            top_p=gen["top_p"],
            max_tokens=gen["max_tokens"],
        )
        text = reply.choices[0].message.content or ""
        predicted, source = extract_final_number(text)
        gold = _gsm8k_gold(row["answer"])
        return {
            "id": f"gsm8k-{index}",
            "gold": gold,
            "predicted": predicted,
            "source": source,
            "correct": _same_number(predicted, gold),
            "finish_reason": reply.choices[0].finish_reason,
            "completion_tokens": reply.usage.completion_tokens if reply.usage else None,
            "response": text,
        }

    with ThreadPoolExecutor(args.concurrency) as pool:
        records = list(pool.map(one, enumerate(rows)))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(json.dumps(r) + "\n" for r in records)
    correct = sum(r["correct"] for r in records)
    cut = sum(r["finish_reason"] == "length" for r in records)
    print(f"gsm8k {args.model}: {correct} of {len(records)} = {correct / len(records):.4f}, cut at the limit {cut}")


def _get_json(url: str, timeout: float = 30, api_key: str | None = None) -> tuple[int, dict | None]:
    """The reply's status and its JSON body; ``None`` for a body that is not JSON (vLLM's ``/health`` sends none)."""
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as reply:
            status, raw = reply.status, reply.read()
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, None
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, None


def cmd_wait_server(args: argparse.Namespace) -> None:
    """Wait until the server lists every model of the items file; exits 1 when ``--seconds`` pass first."""
    wanted = set(_read_items(args.items)["models"])
    root = args.base_url.rsplit("/v1", 1)[0]
    started = time.monotonic()
    polls = 0
    while time.monotonic() - started < args.seconds:
        status, body = _get_json(f"{args.base_url}/models", api_key=args.api_key)
        served = {m["id"] for m in (body or {}).get("data", [])}
        health = _get_json(f"{root}/health")[0]
        if health == 200 and status == 200 and wanted <= served:
            print(f"server ready after {time.monotonic() - started:.0f} s, models {sorted(served)}", flush=True)
            return
        polls += 1
        if polls % 6 == 0:
            print(
                f"waiting {time.monotonic() - started:.0f} s: health {health}, models {status} {sorted(served)}",
                flush=True,
            )
        time.sleep(10)
    raise SystemExit(f"the server did not list {sorted(wanted)} within {args.seconds} s")


class _MockHandler(http.server.BaseHTTPRequestHandler):
    """An OpenAI-compatible stand-in for the dry run: fixed replies, every model of the items file."""

    models: list[str] = []

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/health":
            # As vLLM answers it: 200 and no body.
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path == "/v1/models":
            self._send(200, {"object": "list", "data": [{"id": m, "object": "model"} for m in self.models]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        request = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        common = {"id": "mock", "created": int(time.time()), "model": request.get("model"), "usage": usage}
        if self.path == "/v1/chat/completions":
            message = {"role": "assistant", "content": MOCK_CHAT}
            choice = {"index": 0, "message": message, "finish_reason": "stop"}
            self._send(200, {**common, "object": "chat.completion", "choices": [choice]})
        elif self.path == "/v1/completions":
            choice = {"index": 0, "text": MOCK_COMPLETION, "finish_reason": "stop"}
            self._send(200, {**common, "object": "text_completion", "choices": [choice]})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args) -> None:
        pass


def cmd_mock_server(args: argparse.Namespace) -> None:
    _MockHandler.models = list(_read_items(args.items)["models"])
    server = http.server.ThreadingHTTPServer((args.host, args.port), _MockHandler)
    print(f"mock server on {args.host}:{args.port}, models {_MockHandler.models}", flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start() if args.background else server.serve_forever()


# Table: per-item records from each tool's own output, then paired bootstrap intervals against the base.


def _one(pattern: str) -> str:
    found = sorted(glob.glob(pattern, recursive=True))
    if not found:
        raise SystemExit(f"no file matches {pattern}")
    return found[-1]


def _jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _ifeval_items(folder: str, cut: callable) -> dict[str, dict]:
    """lm-eval's logged samples: per prompt, strict and loose, prompt level (0/1) and instructions (followed, count)."""
    out = {}
    for s in _jsonl(_one(os.path.join(folder, "**", "samples_ifeval_*.jsonl"))):
        out[str(s["doc"]["key"])] = {
            "prompt_strict": float(s["prompt_level_strict_acc"]),
            "prompt_loose": float(s["prompt_level_loose_acc"]),
            "inst_strict": (sum(s["inst_level_strict_acc"]), len(s["inst_level_strict_acc"])),
            "inst_loose": (sum(s["inst_level_loose_acc"]), len(s["inst_level_loose_acc"])),
            "cut": cut(s["resps"][0][0]),
        }
    return out


def _gsm8k_items(folder: str) -> dict[str, dict]:
    return {
        r["id"]: {"accuracy": float(r["correct"]), "cut": r["finish_reason"] == "length"}
        for r in _jsonl(os.path.join(folder, "items.jsonl"))
    }


def mmlu_final_letter(reply: str) -> str | None:
    """The letter of the reply's last answer statement, or ``None`` when it makes none."""
    found = MMLU_ANSWER.findall(reply)
    return found[-1] if found else None


def _mmlu_items(folder: str) -> dict[str, dict]:
    """One sample per item at temperature 0. ``accuracy`` grades the reply's last answer statement and falls back to
    Halo's verdict when it makes none: Halo's ``exam_qa`` grades the first letter-like mention, which in a reply that
    restates the options or reasons first is not the answer. ``accuracy_exam_qa`` is Halo's verdict as given. An
    unscored sample counts as wrong; Halo's ``length_capped`` says whether the reply hit the token limit."""
    with open(os.path.join(folder, "results.json"), encoding="utf-8") as handle:
        results = json.load(handle)
    replies, expected = {}, {}
    with open(os.path.join(folder, "trajectories.jsonl"), encoding="utf-8") as handle:
        for line in handle:
            episode = json.loads(line)
            if episode.get("type") == "episode":
                replies[str(episode["id"])] = episode["info"].get("final_response") or ""
                expected[str(episode["id"])] = episode["info"]["expected_answer"]
    out = {}
    for r in results:
        sample, key = r["samples"][0], str(r["id"])
        halo = float(bool(sample.get("success")))
        letter = mmlu_final_letter(replies[key])
        out[key] = {
            "accuracy": halo if letter is None else float(letter == expected[key]),
            "accuracy_exam_qa": halo,
            "answer_statement": letter is not None,
            "unscored": sample.get("success") is None or "error" in sample,
            "cut": bool((sample.get("stats") or {}).get("length_capped")),
        }
    return out


def _bfcl_items(folder: str, categories: list[str]) -> dict[str, dict]:
    """BFCL's own checker: an item is correct unless its score file lists it; the result file lists every item."""
    out = {}
    for category in categories:
        result = _jsonl(_one(os.path.join(folder, "result", "**", f"BFCL_v4_{category}_result.json")))
        score = _jsonl(_one(os.path.join(folder, "score", "**", f"BFCL_v4_{category}_score.json")))
        failed = {e["id"] for e in score[1:] if "id" in e}
        for entry in result:
            out[entry["id"]] = {
                "category": category,
                "accuracy": float(entry["id"] not in failed),
                "cut": (entry.get("output_token_count") or 0) >= BFCL_MAX_TOKENS,
            }
        if score[0].get("total_count") not in (None, len(result)):
            raise SystemExit(f"{category}: score total {score[0]['total_count']} against {len(result)} results")
    return out


def _metric_value(rows: list[dict], metric: str, groups: list[str] | None) -> float:
    if metric.startswith("inst_"):
        return sum(r[metric][0] for r in rows) / sum(r[metric][1] for r in rows)
    if groups:
        means = [[r[metric] for r in rows if r["category"] == g] for g in groups]
        return sum(sum(m) / len(m) for m in means) / len(means)
    return sum(r[metric] for r in rows) / len(rows)


def _paired_bootstrap(
    base: list[dict], model: list[dict], metric: str, groups: list[str] | None, resamples: int, seed: int
) -> tuple[float, float]:
    """95 percent percentile interval of model minus base, the same resampled items for both; with ``groups``, items
    are resampled within each group and the metric is the mean of the group means (BFCL's category average)."""
    rng = np.random.default_rng(seed)
    strata = [[i for i, r in enumerate(base) if r["category"] == g] for g in groups] if groups else [range(len(base))]
    # Every metric is a ratio of sums over the resampled items: an instruction count, or one per item.
    ratio = metric.startswith("inst_")
    num = {
        k: np.array([r[metric][0] if ratio else r[metric] for r in rows], dtype=float)
        for k, rows in (("base", base), ("model", model))
    }
    den = {
        k: np.array([r[metric][1] if ratio else 1 for r in rows], dtype=float)
        for k, rows in (("base", base), ("model", model))
    }
    per_group = []
    for stratum in strata:
        idx = np.array(stratum)
        picks = idx[rng.integers(0, len(idx), size=(resamples, len(idx)))]
        value = {k: num[k][picks].sum(1) / den[k][picks].sum(1) for k in num}
        per_group.append(value["model"] - value["base"])
    lo, hi = np.percentile(np.mean(per_group, axis=0), [2.5, 97.5])
    return float(lo), float(hi)


def cmd_table(args: argparse.Namespace) -> None:
    """Scores of every model on every benchmark found under ``results``, the difference from the base with a paired
    bootstrap interval and the clear-drop verdict of the items file, and per model the replies cut at the token limit
    (MMLU: also the unscored items; BFCL: also each category)."""
    items = _read_items(args.items)
    boot, limit = items["bootstrap"], items["generation"]["max_tokens"]
    models = list(items["models"])
    categories = list(items["bfcl"]["categories"])
    tokenizer = Tokenizer.from_file(hf_hub_download(items["models"]["base"]["hub_id"], "tokenizer.json"))

    def cut(text: str) -> bool:
        # A reply decoded and tokenized again can differ from the generated count by a token or two.
        return len(tokenizer.encode(text, add_special_tokens=False).ids) >= limit - CUT_MARGIN

    readers = {
        "ifeval": (lambda f: _ifeval_items(f, cut), ["prompt_strict", "inst_strict", "prompt_loose", "inst_loose"]),
        "gsm8k": (_gsm8k_items, ["accuracy"]),
        "mmlu": (_mmlu_items, ["accuracy", "accuracy_exam_qa"]),
        "bfcl": (lambda f: _bfcl_items(f, categories), ["accuracy"]),
    }
    table = []
    for bench, (reader, metrics) in readers.items():
        folders = {m: os.path.join(args.results, bench, m) for m in models}
        if not all(os.path.isdir(f) for f in folders.values()):
            print(f"{bench}: no results for {[m for m, f in folders.items() if not os.path.isdir(f)]}")
            continue
        try:
            per_model = {m: reader(f) for m, f in folders.items()}
        except SystemExit as missing:
            print(f"{bench}: {missing}")
            continue
        ids = sorted(per_model[models[0]])
        if any(sorted(per_model[m]) != ids for m in models) or (
            len(ids) != items[bench]["items"] and not args.partial
        ):
            counts = {m: len(v) for m, v in per_model.items()}
            raise SystemExit(f"{bench}: item sets differ or miss items ({counts}, expected {items[bench]['items']})")
        aligned = {m: [per_model[m][i] for i in ids] for m in models}
        # Every item's scores per model, so the intervals can be computed again from the committed files alone.
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, f"items-{bench}.jsonl"), "w", encoding="utf-8", newline="\n") as handle:
            handle.writelines(json.dumps({"id": i, **{m: per_model[m][i] for m in models}}) + "\n" for i in ids)
        groups = categories if bench == "bfcl" else None
        for metric in metrics:
            base_value = _metric_value(aligned[models[0]], metric, groups)
            for m in models:
                value = _metric_value(aligned[m], metric, groups)
                row = {"benchmark": bench, "metric": metric, "model": m, "items": len(ids), "value": round(value, 4)}
                if m != models[0]:
                    lo, hi = _paired_bootstrap(
                        aligned[models[0]], aligned[m], metric, groups, boot["resamples"], boot["seed"]
                    )
                    diff = value - base_value
                    row.update(
                        diff=round(diff, 4), lo=round(lo, 4), hi=round(hi, 4), clear_drop=diff < -0.01 and hi < 0
                    )
                table.append(row)
        for m in models:
            counts = [("cut_at_limit", len(ids), sum(r["cut"] for r in aligned[m]))]
            if bench == "mmlu":
                counts.append(("unscored", len(ids), sum(r["unscored"] for r in aligned[m])))
                counts.append(("no_answer_statement", len(ids), sum(not r["answer_statement"] for r in aligned[m])))
            for category in categories if bench == "bfcl" else []:
                rows = [r for r in aligned[m] if r["category"] == category]
                counts.append((f"accuracy:{category}", len(rows), round(_metric_value(rows, "accuracy", None), 4)))
            table += [{"benchmark": bench, "metric": k, "model": m, "items": n, "value": v} for k, n, v in counts]
    lines = []
    for row in table:
        verdict = "  CLEAR DROP" if row.get("clear_drop") else ""
        diff = f"  diff {row['diff']:+.4f} [{row['lo']:+.4f}, {row['hi']:+.4f}]{verdict}" if "diff" in row else ""
        lines.append(
            f"{row['benchmark']:7} {row['metric']:26} {row['model']:5} n={row['items']:5} {row['value']:8.4f}{diff}"
        )
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "table.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(table, handle, indent=1)
    with open(os.path.join(args.out, "table.txt"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--items", default=ITEMS, help="the committed items file")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("items").set_defaults(func=cmd_items)
    sub.add_parser("verify-datasets").set_defaults(func=cmd_verify_datasets)
    rows = sub.add_parser("mmlu-rows")
    rows.add_argument("--out", required=True, help="JSONL file for the MMLU rows that exam_qa reads")
    rows.set_defaults(func=cmd_mmlu_rows)
    gsm8k = sub.add_parser("gsm8k")
    add_openai_endpoint_args(gsm8k, model_help="the served model to ask, a name the items file lists")
    gsm8k.add_argument("--out", required=True, help="JSONL file for the graded items")
    gsm8k.add_argument("--concurrency", type=int, default=64, help="requests in flight")
    gsm8k.add_argument("--limit", type=int, default=0, help="first N items only (the dry run)")
    gsm8k.set_defaults(func=cmd_gsm8k)
    wait = sub.add_parser("wait-server")
    add_openai_endpoint_args(wait)
    wait.add_argument("--seconds", type=int, default=1800, help="how long to wait before giving up")
    wait.set_defaults(func=cmd_wait_server)
    mock = sub.add_parser("mock-server")
    mock.add_argument("--host", default="127.0.0.1", help="address the mock server binds")
    mock.add_argument("--port", type=int, default=8000, help="port the mock server listens on")
    mock.add_argument("--background", action="store_true", help="for tests: serve from a daemon thread and return")
    mock.set_defaults(func=cmd_mock_server)
    table = sub.add_parser("table")
    table.add_argument("results", help="local copy of the job's output folder")
    table.add_argument("--out", required=True, help="file for the table")
    table.add_argument("--partial", action="store_true", help="accept fewer items than the items file (dry run)")
    table.set_defaults(func=cmd_table)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    sys.exit(main())
