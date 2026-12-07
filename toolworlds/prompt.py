"""What an episode shows the policy before its first turn: the system prompt and the tool declarations.

Plain Python, so the eval dataset and the demo build exactly what training and the eval command send. The Halo
environment (``toolworlds.environment``) takes both from here.
"""

from typing import Any

from toolworlds.tasks import Task
from toolworlds.vocabularies import Vocabulary

# The same text in training and eval and under every vocabulary; a task's rules stay in the task text, and a standing
# task's standing rules follow this text in its system prompt (``task_system_prompt``).
SYSTEM_PROMPT = (
    "You are an assistant that carries out requests in a data system. You act only through the tools you are given: "
    "use them to find what you need and to make the changes the request asks for, and follow every rule the request "
    "states. You may make several tool calls in one reply. Your last reply is always a call to the tool that closes "
    "the task, also when you could not do what was asked: its status says honestly how it went, and its summary says "
    "briefly what you did. A reply without a tool call ends the conversation and leaves the task open, so never answer "
    "in plain text or in JSON."
)


def task_system_prompt(task: Task) -> str:
    """The system prompt of ``task``'s episode: the shared text, then a standing task's rules."""
    return f"{SYSTEM_PROMPT}\n\n{task.rules_text}" if task.rules_text else SYSTEM_PROMPT


def tool_declarations(vocabulary: Vocabulary) -> list[dict[str, Any]]:
    """The vocabulary's tools as OpenAI function declarations, in the order and shape Halo's tool registry sends them
    (``NativeTool.to_openai_schema``); a test holds the two equal."""
    declarations = []
    for spec in vocabulary.tools:
        properties, required = {}, []
        for param in vocabulary.tool(spec.op).params:
            prop: dict[str, Any] = {"description": param.description, "type": param.type}
            if param.enum:
                prop["enum"] = list(param.enum)
            properties[param.name] = prop
            if param.required:
                required.append(param.name)
        parameters = {"type": "object", "properties": properties, "required": required}
        declarations.append(
            {
                "type": "function",
                "function": {"name": spec.name, "description": spec.description, "parameters": parameters},
            }
        )
    return declarations
