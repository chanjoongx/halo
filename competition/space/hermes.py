"""What vLLM's OpenAI server does around one chat turn with tools, for a backend without a server: the messages as the
chat template reads them, and the hermes tool parser's reading of a reply (vLLM 0.32.0,
``vllm.tool_parsers.hermes_tool_parser.Hermes2ProToolParser.extract_tool_calls``).
"""

import contextlib
import json
import re
import uuid

TOOL_CALL_START = "<tool_call>"
TOOL_CALL = re.compile(r"<tool_call>(.*?)</tool_call>|<tool_call>(.*)", re.DOTALL)


def template_messages(messages: list[dict]) -> list[dict]:
    """The messages with each assistant tool call's JSON arguments parsed, as the chat template reads them; arguments
    that are not JSON stay a string."""
    out = []
    for message in messages:
        message = dict(message)
        if message.get("tool_calls"):
            calls = []
            for call in message["tool_calls"]:
                function = dict(call.get("function") or {})
                if isinstance(function.get("arguments"), str):
                    with contextlib.suppress(json.JSONDecodeError):
                        function["arguments"] = json.loads(function["arguments"])
                calls.append({**call, "function": function})
            message["tool_calls"] = calls
        out.append(message)
    return out


def parse_reply(text: str) -> tuple[str | None, list[dict]]:
    """The reply's content and tool calls as vLLM's hermes parser returns them: every ``<tool_call>`` block (the last
    one may be unclosed) as JSON with ``name`` and ``arguments``; if any block fails, no calls and the whole text."""
    if TOOL_CALL_START not in text:
        return text, []
    try:
        calls = []
        for closed, unclosed in TOOL_CALL.findall(text):
            call = json.loads(closed if closed else unclosed)
            calls.append(
                {
                    "id": f"chatcmpl-tool-{uuid.uuid4().hex}",
                    "type": "function",
                    "function": {"name": call["name"], "arguments": json.dumps(call["arguments"], ensure_ascii=False)},
                }
            )
    except Exception:
        return text, []
    content = text[: text.find(TOOL_CALL_START)]
    return (content or None), calls
