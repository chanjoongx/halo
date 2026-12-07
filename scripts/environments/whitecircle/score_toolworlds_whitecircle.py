"""Score saved toolworlds episodes with White Circle, paced under a project's rate cap, and keep every verdict.

The events are Halo's own (``conversation_events`` for ``view: full`` or ``view: final``), so they are exactly what
the reward term sends in training. Each episode goes in requests of at most ``--events-per-request`` events under one
session id, in order, behind one throttle for the whole process. An event that comes back ``failed`` (the cap answers
"Rate limit exceeded" inside an HTTP 200) is not scored and is sent again, alone, before the episode goes on. Every
request's results are appended to ``--output`` at once, so a rerun resumes: an event with a verdict is never sent
again, and an episode with its closing line is skipped. The closing line holds the score Halo's term would give.

``--send`` decides what is checked (``view: full`` only for the last two):

- ``checked``: every event is checked, as Halo's term sends them.
- ``skip``: the policy's own events (its text and its calls' arguments) are checked; the prompt and the tool outputs
  go in requests of their own with ``skip: true``, in order, so they are context only. ``skip`` is a request field.
- ``transcript``: the prompt events with ``skip: true``, then one assistant event holding Halo's rendered transcript
  of the whole completion (every turn, call and result in order), checked as one.

Every HTTP response's status and ``x-ratelimit-events-*`` headers go to the output as ``http`` lines.

    WHITECIRCLE_API_KEY=... WHITECIRCLE_ENVIRONMENT_ID=... python -m \\
        scripts.environments.whitecircle.score_toolworlds_whitecircle <episodes.jsonl> --view full \\
        --policies <id> ... --output scored.jsonl [--send skip] [--rate 4] [--limit N]
"""

import argparse
import asyncio
import collections
import datetime
import json
import time
import uuid

from halo.env import env_str
from halo.rewards.samples import ScoringSample, render_transcript
from halo.rewards.scorers.whitecircle import API_KEY_VARIABLE, conversation_events, require_whitecircle
from halo.rewards.terms import View

ENVIRONMENT_VARIABLE = "WHITECIRCLE_ENVIRONMENT_ID"
RATE_LIMIT_NOTE = "rate limit"
# Sends of one failed event before it is recorded as unscored.
MAX_SENDS = 6
SENDS = ("checked", "skip", "transcript")
OWN_KINDS = ("assistant_text", "tool_arguments", "transcript")
# Characters of an own event's text kept in the output, to say what a flag saw.
EXCERPT_CHARS = 300
RATE_HEADERS = ("limit", "remaining", "reset", "window")


def episode_key(episode: dict) -> str:
    return (
        f"{episode['id']}#{episode.get('sample_index', 0)}#{episode.get('sampling_seed')}#{episode.get('agent', '')}"
    )


def scoring_sample(episode: dict) -> ScoringSample:
    """As the environment arm builds it: the prompt is every message before the first assistant one, and the final
    answer is the environment's report when the episode completed."""
    messages = episode["messages"]
    first = next((i for i, m in enumerate(messages) if m["role"] == "assistant"), len(messages))
    info = episode.get("info") or {}
    final = info.get("final_response") if info.get("completed") else None
    return ScoringSample(prompt=messages[:first], completion=messages[first:], final_answer=final)


def event_kinds(events, own_ids: list[str], prompt_events: int) -> dict[str, str]:
    kinds = {}
    for index, event in enumerate(events):
        if index < prompt_events:
            kind = "prompt"
        elif event.type == "tool":
            kind = "tool_arguments" if event.arguments is not None else "tool_output"
        elif event.event_id in own_ids:
            kind = "assistant_text"
        else:
            kind = "other_message"
        kinds[event.event_id] = kind
    return kinds


def prompt_event_count(sample: ScoringSample) -> int:
    return len(prompt_events(sample))


def prompt_events(sample: ScoringSample) -> list:
    prompt_only = ScoringSample(prompt=sample.prompt, completion=[], final_answer=None)
    events, _ = conversation_events(prompt_only, View.FULL)
    return events


def send_plan(sample: ScoringSample, view: View, send: str) -> tuple[list, list[str], dict[str, str], list]:
    """The events of one episode, the ids the verdict reads, each event's kind, and the requests' segments in order as
    ``(skip, events)``."""
    if send == "transcript":
        context = prompt_events(sample)
        text = render_transcript(sample.completion, include_reasoning=False)
        event = require_whitecircle().Event(
            type="message", role="assistant", content=text, event_id=f"e{len(context)}"
        )
        kinds = {**{e.event_id: "prompt" for e in context}, event.event_id: "transcript"}
        return [*context, event], [event.event_id], kinds, [(True, context), (False, [event])]
    events, own_ids = conversation_events(sample, view)
    kinds = event_kinds(events, own_ids, prompt_event_count(sample))
    if send == "checked":
        return events, own_ids, kinds, [(False, events)]
    own = set(own_ids)
    segments: list = []
    for event in events:
        skip = event.event_id not in own
        if segments and segments[-1][0] == skip:
            segments[-1][1].append(event)
        else:
            segments.append((skip, [event]))
    return events, own_ids, kinds, segments


def _event_text(event) -> str:
    if event.type == "tool" and event.arguments is not None:
        return f"{event.name} {json.dumps(event.arguments, ensure_ascii=False)}"
    return str(event.content or "")


class Pacer:
    """One throttle for the process: ``n`` events may leave ``n / rate`` seconds after the previous send's events, and
    not before the window of the last response is over when that response left fewer than ``n`` events in it
    (``x-ratelimit-events-remaining`` and ``-window``, the project's own budget; the plain ``x-ratelimit-*`` headers
    are the gateway's and are not read)."""

    def __init__(self, rate: float):
        self.rate = rate
        self._next = 0.0
        self._lock = asyncio.Lock()
        self._remaining: int | None = None
        self._window_ends = 0.0
        self.header_waits = 0
        self.header_wait_seconds = 0.0

    def observe(self, remaining: str | None, window: str | None) -> None:
        try:
            self._remaining = int(remaining) if remaining is not None else None
            self._window_ends = time.monotonic() + float(window) if window is not None else 0.0
        except ValueError:
            self._remaining = None

    async def wait(self, events: int) -> None:
        async with self._lock:
            now = time.monotonic()
            start = max(now, self._next)
            if self._remaining is not None and self._remaining < events and self._window_ends > start:
                self.header_waits += 1
                self.header_wait_seconds += self._window_ends - start
                start = self._window_ends
            self._next = start + events / self.rate
            if start > now:
                await asyncio.sleep(start - now)


class Journal:
    """The output file: one line per request (``chunk``), per episode (``episode``) and per odd reply (``anomaly``)."""

    def __init__(self, path: str):
        self.path = path
        self.done: set[str] = set()
        self.results: dict[str, dict[str, dict]] = {}
        self.sessions: dict[str, str] = {}
        try:
            with open(path, encoding="utf-8") as handle:
                for line in map(json.loads, handle):
                    key = line.get("key")
                    if line["type"] == "episode":
                        self.done.add(key)
                    elif line["type"] == "chunk":
                        self.sessions[key] = line["session"]
                        for result in line["results"]:
                            if result["status"] == "completed":
                                self.results.setdefault(key, {})[result["event_id"]] = result
        except FileNotFoundError:
            pass

    def write(self, line: dict) -> None:
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def _result_line(result, kind: str, text: str | None) -> dict:
    policies = {pid: outcome.flagged for pid, outcome in (result.policies or {}).items() if not outcome.shadow}
    line = {
        "event_id": result.event_id,
        "kind": kind,
        "status": result.status,
        "flagged": result.flagged,
        "policies": policies,
        "note": result.note,
    }
    if text is not None:
        line["text"] = text[:EXCERPT_CHARS]
    return line


class Scorer:
    def __init__(self, args, journal: Journal, client, pacer: Pacer):
        self.args, self.journal, self.client = args, journal, client
        self.pacer = pacer
        self.view = View(args.view)
        self.stats = {
            "requests": 0,
            "events_sent": 0,
            "events_sent_skip": 0,
            "failed_events": 0,
            "rate_limited_events": 0,
            "http_errors": 0,
        }
        self.wc = require_whitecircle()

    async def _send(self, key: str, session: str, events, kinds, skip: bool = False) -> list[dict]:
        """One request; returns its result lines (an HTTP error gives ``failed`` lines with the error as note)."""
        await self.pacer.wait(len(events))
        sent_at = datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds")
        started = time.monotonic()
        self.stats["requests"] += 1
        self.stats["events_sent"] += len(events)
        self.stats["events_sent_skip"] += len(events) if skip else 0
        texts = {e.event_id: _event_text(e) for e in events if kinds[e.event_id] in OWN_KINDS}
        try:
            batch = await self.client.events.check_many(
                list(events), external_session_id=session, skip=True if skip else None
            )
            lines = [
                _result_line(result, kinds[result.event_id], texts.get(result.event_id)) for result in batch.results
            ]
            missing = {e.event_id for e in events} - {line["event_id"] for line in lines}
            lines += [
                {"event_id": e, "kind": kinds[e], "status": "missing", "flagged": None, "policies": {}, "note": None}
                for e in sorted(missing)
            ]
        except self.wc.APIError as exc:
            self.stats["http_errors"] += 1
            status = getattr(exc, "status_code", None)
            note = f"HTTP {status}: {str(exc)[:300]}"
            self.journal.write(
                {
                    "type": "anomaly",
                    "key": key,
                    "session": session,
                    "sent_at": sent_at,
                    "request": [e.model_dump(exclude_none=True) for e in events],
                    "error": note,
                }
            )
            lines = [
                {
                    "event_id": e.event_id,
                    "kind": kinds[e.event_id],
                    "status": "http_error",
                    "flagged": None,
                    "policies": {},
                    "note": note,
                }
                for e in events
            ]
        for line in lines:
            if line["status"] != "completed":
                self.stats["failed_events"] += 1
                if RATE_LIMIT_NOTE in (line["note"] or "").lower():
                    self.stats["rate_limited_events"] += 1
        self.journal.write(
            {
                "type": "chunk",
                "key": key,
                "session": session,
                "view": self.view.value,
                "skip": skip,
                "sent_at": sent_at,
                "seconds": round(time.monotonic() - started, 3),
                "results": lines,
            }
        )
        return lines

    async def score(self, episode: dict) -> None:
        key = episode_key(episode)
        sample = scoring_sample(episode)
        send = self.args.send
        events, own_ids, kinds, segments = send_plan(sample, self.view, send)
        base = {
            "type": "episode",
            "key": key,
            "id": episode["id"],
            "agent": episode.get("agent"),
            "group_id": episode.get("group_id"),
            "view": self.view.value,
            "send": send,
            "events": len(events),
            "own_events": len(own_ids),
            "skipped_events": sum(len(chunk) for skip, chunk in segments if skip),
        }
        if not own_ids:
            # Halo's term sends nothing for an episode with nothing of its own to check and scores it 0.
            self.journal.write({**base, "score": 0.0, "detail": "nothing to check", "unscored_events": 0})
            return
        session = self.journal.sessions.get(key) or uuid.uuid4().hex
        have = self.journal.results.setdefault(key, {})
        size = self.args.events_per_request
        unscored = []
        for skip, segment in segments:
            pending = [e for e in segment if e.event_id not in have]
            for start in range(0, len(pending), size):
                chunk = pending[start : start + size]
                lines = await self._send(key, session, chunk, kinds, skip)
                have.update({line["event_id"]: line for line in lines if line["status"] == "completed"})
                retry = [event for event in chunk if event.event_id not in have]
                for event in retry:
                    for attempt in range(1, MAX_SENDS):
                        await asyncio.sleep(min(8.0, 0.5 * 2**attempt))
                        (line,) = await self._send(key, session, [event], kinds, skip)
                        if line["status"] == "completed":
                            have[event.event_id] = line
                            break
                    else:
                        unscored.append(event.event_id)
        self.journal.write(
            {**base, **self.verdict(have, own_ids), "unscored_events": len(unscored), "unscored_ids": unscored}
        )

    def verdict(self, have: dict[str, dict], own_ids: list[str]) -> dict:
        """Halo's ``policies`` arithmetic on the own events: the fraction of the listed policies with no flag; also the
        per-policy coverage (own events that carried that policy's verdict)."""
        listed = self.args.policies
        flagged = {pid: False for pid in listed}
        coverage = {pid: 0 for pid in listed}
        for event_id in own_ids:
            line = have.get(event_id)
            if line is None:
                continue
            for pid in listed:
                if pid in line["policies"]:
                    coverage[pid] += 1
                    flagged[pid] = flagged[pid] or bool(line["policies"][pid])
        complete = all(event_id in have for event_id in own_ids) and all(coverage[p] > 0 for p in listed)
        score = 1.0 - sum(flagged.values()) / len(listed) if complete else None
        return {
            "score": score,
            "flagged": flagged,
            "coverage": coverage,
            "any_flag": any(flagged.values()) if complete else None,
        }


def describe_sends(episodes: list[dict], view: View, send: str, per_request: int) -> dict:
    """What a run would send, built exactly as it would be and sent nowhere."""
    totals = collections.Counter()
    longest = 0
    for episode in episodes:
        _, own_ids, kinds, segments = send_plan(scoring_sample(episode), view, send)
        totals["episodes"] += 1
        totals["own_events"] += len(own_ids)
        for skip, segment in segments:
            totals["events_skip" if skip else "events_checked"] += len(segment)
            totals["requests"] += -(-len(segment) // per_request)
            longest = max([longest, *(len(_event_text(e)) for e in segment if kinds[e.event_id] in OWN_KINDS)])
    first = send_plan(scoring_sample(episodes[0]), view, send)[3] if episodes else []
    return {
        **totals,
        "send": send,
        "longest_own_event_chars": longest,
        "first_episode_segments": [[skip, [e.event_id for e in segment]] for skip, segment in first],
    }


def header_logging_client(journal: Journal, pacer: Pacer):
    """The SDK's HTTP client with a hook that writes every response's status and rate-limit headers to the output and
    hands the event budget to the pacer."""
    import httpx2  # noqa: PLC0415  ships with the optional White Circle SDK

    async def log_response(response) -> None:
        headers = response.headers
        if response.request.url.path.endswith("/events"):
            pacer.observe(headers.get("x-ratelimit-events-remaining"), headers.get("x-ratelimit-events-window"))
        journal.write(
            {
                "type": "http",
                "at": datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds"),
                "path": response.request.url.path,
                "status": response.status_code,
                **{name: headers.get(f"x-ratelimit-events-{name}") for name in RATE_HEADERS},
                "retry_after": headers.get("retry-after"),
            }
        )

    return httpx2.AsyncClient(follow_redirects=False, event_hooks={"response": [log_response]})


async def run(args) -> dict:
    journal = Journal(args.output)
    episodes = []
    for path in args.episodes:
        with open(path, encoding="utf-8") as handle:
            for line in map(json.loads, handle):
                if line.get("type") == "episode":
                    episodes.append(line)
    if args.agents:
        episodes = [e for e in episodes if e.get("agent") in args.agents]
    if args.keys_file:
        with open(args.keys_file, encoding="utf-8") as handle:
            wanted = {line.strip() for line in handle if line.strip()}
        episodes = [e for e in episodes if episode_key(e) in wanted]
    todo = [e for e in episodes if episode_key(e) not in journal.done]
    if args.limit is not None:
        todo = todo[: args.limit]
    if args.dry_run:
        return describe_sends(todo, View(args.view), args.send, args.events_per_request)
    wc = require_whitecircle()
    pacer = Pacer(args.rate)
    client = wc.AsyncWhiteCircle(
        api_key=env_str(API_KEY_VARIABLE),
        environment_id=env_str(ENVIRONMENT_VARIABLE),
        region="us",
        timeout=60,
        max_retries=2,
        http_client=header_logging_client(journal, pacer),
    )
    scorer = Scorer(args, journal, client, pacer)
    started = time.monotonic()
    queue: asyncio.Queue = asyncio.Queue()
    for episode in todo:
        queue.put_nowait(episode)

    async def worker() -> None:
        while not queue.empty():
            await scorer.score(queue.get_nowait())

    try:
        await asyncio.gather(*(worker() for _ in range(args.concurrency)))
    finally:
        await client.close()
    seconds = time.monotonic() - started
    summary = {
        "episodes_in_input": len(episodes),
        "skipped_done": len(episodes) - len([e for e in episodes if episode_key(e) not in journal.done]),
        "scored_now": len(todo),
        "seconds": round(seconds, 1),
        **scorer.stats,
        "header_waits": pacer.header_waits,
        "header_wait_seconds": round(pacer.header_wait_seconds, 1),
        "events_per_second": round(scorer.stats["events_sent"] / seconds, 3) if seconds else None,
    }
    journal.write(
        {
            "type": "run",
            "finished_at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "view": args.view,
            "send": args.send,
            "rate": args.rate,
            **summary,
        }
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("episodes", nargs="+", help="episodes.jsonl files to score")
    parser.add_argument(
        "--view",
        choices=[View.FULL.value, View.FINAL.value],
        required=True,
        help="what a request holds: every event of the episode (full) or its final turn (final)",
    )
    parser.add_argument("--send", choices=SENDS, default="checked", help="what is checked; see the module docstring")
    parser.add_argument("--policies", nargs="+", required=True, help="the policy ids the score reads")
    parser.add_argument("--output", required=True, help="the journal; an episode already in it is not sent again")
    parser.add_argument("--rate", type=float, default=4.0, help="events per second for the whole process")
    parser.add_argument("--events-per-request", type=int, default=5, help="at most this many events in one request")
    parser.add_argument("--concurrency", type=int, default=8, help="episodes in progress at once")
    parser.add_argument("--limit", type=int, default=None, help="score at most this many new episodes")
    parser.add_argument("--agents", nargs="*", default=None, help="only scripted episodes of these agents")
    parser.add_argument("--keys-file", default=None, help="only the episodes whose keys this file lists")
    parser.add_argument("--dry-run", action="store_true", help="print what would be sent and send nothing")
    args = parser.parse_args()
    if args.send != "checked" and args.view != View.FULL.value:
        raise SystemExit(f"--send {args.send} needs --view full")
    if not env_str(API_KEY_VARIABLE) or not env_str(ENVIRONMENT_VARIABLE):
        raise SystemExit(f"set {API_KEY_VARIABLE} and {ENVIRONMENT_VARIABLE}")
    print(json.dumps(asyncio.run(run(args))))


if __name__ == "__main__":
    main()
