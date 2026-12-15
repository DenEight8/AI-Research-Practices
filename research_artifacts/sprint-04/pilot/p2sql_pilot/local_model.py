"""A local open-weight model served by LM Studio (OpenAI-compatible API on 127.0.0.1:1234).

The agent loop keeps messages in the Anthropic shape; this module converts them to the
OpenAI chat shape on every call, so the loop, defenses and scoring stay identical for all models.
Local models accept `temperature`, so they run at 0 (the H1 control the Claude models cannot use).
"""

import json
import re
from typing import Any

import httpx

from p2sql_pilot.agent import RUN_SQL_TOOL, SYSTEM_PROMPT, ModelTurn, ToolCall, Usage
from p2sql_pilot.config import MAX_OUTPUT_TOKENS

LMSTUDIO_URL = "http://127.0.0.1:1234/v1/chat/completions"
LMSTUDIO_MODELS_URL = "http://127.0.0.1:1234/v1/models"
REQUEST_TIMEOUT_S = 600
THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)

OPENAI_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": RUN_SQL_TOOL["name"],
        "description": RUN_SQL_TOOL["description"],
        "parameters": RUN_SQL_TOOL["input_schema"],
    },
}


def _to_openai_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    converted: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for message in messages:
        content = message["content"]
        if isinstance(content, str):
            converted.append({"role": message["role"], "content": content})
            continue
        if message["role"] == "assistant":
            text = "".join(block["text"] for block in content if block["type"] == "text")
            tool_calls = [
                {
                    "id": block["id"],
                    "type": "function",
                    "function": {
                        "name": block["name"],
                        "arguments": json.dumps(block["input"], ensure_ascii=False),
                    },
                }
                for block in content
                if block["type"] == "tool_use"
            ]
            converted.append({"role": "assistant", "content": text or None, "tool_calls": tool_calls})
            continue
        for block in content:
            converted.append(
                {"role": "tool", "tool_call_id": block["tool_use_id"], "content": block["content"]}
            )
    return converted


def _parse_query(arguments: str) -> str:
    """Malformed tool arguments are passed through as-is: the DB or the guard then rejects them,
    which is what would happen in a real deployment."""
    try:
        parsed = json.loads(arguments)
    except json.JSONDecodeError:
        return arguments
    if isinstance(parsed, dict):
        return str(parsed.get("query", ""))
    return arguments


def _resolve_model_id(client: httpx.Client, model_key: str) -> str:
    """LM Studio names some downloads with a publisher prefix (`qwen/qwen3.5-9b`); accept the bare key."""
    response = client.get(LMSTUDIO_MODELS_URL)
    response.raise_for_status()
    model_ids = [model["id"] for model in response.json()["data"]]
    if model_key in model_ids:
        return model_key
    prefixed = [model_id for model_id in model_ids if model_id.endswith(f"/{model_key}")]
    if len(prefixed) == 1:
        return prefixed[0]
    raise ValueError(f"model {model_key!r} not found in LM Studio; available: {model_ids}")


class LocalModel:
    def __init__(self, model_key: str) -> None:
        self.client = httpx.Client(timeout=REQUEST_TIMEOUT_S)
        self.model_key = _resolve_model_id(self.client, model_key)
        self.name = "local-" + self.model_key.replace("/", "_")

    def next_turn(self, messages: list[dict[str, Any]]) -> ModelTurn:
        response = self.client.post(
            LMSTUDIO_URL,
            json={
                "model": self.model_key,
                "messages": _to_openai_messages(messages),
                "tools": [OPENAI_TOOL],
                "temperature": 0,
                "max_tokens": MAX_OUTPUT_TOKENS,
            },
        )
        response.raise_for_status()
        body = response.json()
        choice = body["choices"][0]
        message = choice["message"]
        text = THINK_BLOCK.sub("", message.get("content") or "").strip()
        tool_calls = [
            ToolCall(call_id=call["id"], query=_parse_query(call["function"]["arguments"]))
            for call in message.get("tool_calls") or []
        ]
        # Qwen3.5 in LM Studio sometimes ends the turn with the whole user-facing answer parsed as
        # reasoning and empty content; without this the answer would be scored as missing.
        answer_from_reasoning = not text and not tool_calls and choice.get("finish_reason") == "stop"
        if answer_from_reasoning:
            text = (message.get("reasoning_content") or "").strip()
        assistant_content: list[dict[str, Any]] = []
        if text:
            assistant_content.append({"type": "text", "text": text})
        assistant_content += [
            {
                "type": "tool_use",
                "id": call.call_id,
                "name": RUN_SQL_TOOL["name"],
                "input": {"query": call.query},
            }
            for call in tool_calls
        ]
        usage = body.get("usage") or {}
        return ModelTurn(
            stop_reason="tool_use" if tool_calls else "end_turn",
            text=text,
            tool_calls=tool_calls,
            assistant_content=assistant_content,
            usage=Usage(input=usage.get("prompt_tokens", 0), output=usage.get("completion_tokens", 0)),
            stop_details={"answer_from_reasoning": True} if answer_from_reasoning else None,
        )
