"""Replies for the hermes parity check, and the comparison of the Space's parser with vLLM's on them.

    python hermes_parity.py cases <recorded.json> <cases.json>
    python hermes_parity.py compare <cases.json> <vllm.json>

Cases: every assistant turn of the Space's recorded episodes written back as the model writes it (text, then each call
as a <tool_call> block of Qwen's chat template), plus hand-made edge cases.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "space"))
from hermes import parse_reply  # noqa: E402

EDGE = [
    "",
    "plain text, no call",
    '<tool_call>\n{"name": "a", "arguments": {"x": 1}}\n</tool_call>',
    'Looking first.\n<tool_call>\n{"name": "a", "arguments": {"x": "é"}}\n</tool_call>',
    '<tool_call>\n{"name": "a", "arguments": {}}\n</tool_call>\n<tool_call>\n{"name": "b", "arguments": {"y": [1, 2]}}\n</tool_call>',
    '<tool_call>\n{"name": "a", "arguments": {"x": 1}}',
    '<tool_call>\n{"name": "a", "arguments": {"x": 1}\n</tool_call>',
    '<tool_call>\n{"name": "a"}\n</tool_call>',
    '<tool_call>\n{"arguments": {"x": 1}}\n</tool_call>',
    "<tool_call>\n[1, 2]\n</tool_call>",
    '<tool_call>{"name": "a", "arguments": "{\\"x\\": 1}"}</tool_call>',
    'text <tool_call>{"name": "a", "arguments": null}</tool_call> trailing',
    '<tool_call>\n{"name": "a", "arguments": {"x": 1}}\n</tool_call>\n<tool_call>\n{"name": "b", "arguments": {',
    "</tool_call> stray end tag",
]


def cases(recorded: str, out: str) -> None:
    saved = json.loads(Path(recorded).read_text(encoding="utf-8"))
    texts = []
    for episode in saved["episodes"]:
        for message in episode["messages"]:
            if message.get("role") != "assistant":
                continue
            text = message.get("content") or ""
            for call in message.get("tool_calls") or []:
                function = call.get("function", call)
                arguments = function.get("arguments")
                arguments = json.loads(arguments) if isinstance(arguments, str) and arguments else arguments or {}
                block = json.dumps({"name": function.get("name"), "arguments": arguments}, ensure_ascii=False)
                text += f"\n<tool_call>\n{block}\n</tool_call>"
            texts.append(text.lstrip("\n") if not message.get("content") else text)
    Path(out).write_text(json.dumps(texts + EDGE, ensure_ascii=False), encoding="utf-8")
    sys.stdout.write(f"{len(texts)} turns from {len(saved['episodes'])} episodes, {len(EDGE)} edge cases\n")


def compare(cases_file: str, vllm_file: str) -> None:
    texts = json.loads(Path(cases_file).read_text(encoding="utf-8"))
    theirs = json.loads(Path(vllm_file).read_text(encoding="utf-8"))
    same, differ = 0, []
    for index, (text, vllm) in enumerate(zip(texts, theirs, strict=True)):
        content, calls = parse_reply(text)
        ours = {
            "tools_called": bool(calls),
            "content": content,
            "calls": [[c["function"]["name"], c["function"]["arguments"]] for c in calls],
        }
        if ours == vllm:
            same += 1
        else:
            differ.append({"case": index, "text": text[:200], "ours": ours, "vllm": vllm})
    with_calls = sum(bool(v["calls"]) for v in theirs)
    sys.stdout.write(f"{same} of {len(texts)} replies parsed the same ({with_calls} with calls by vLLM)\n")
    for item in differ[:10]:
        sys.stdout.write(json.dumps(item, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    {"cases": cases, "compare": compare}[sys.argv[1]](*sys.argv[2:])
