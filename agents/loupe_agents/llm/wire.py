"""Conversion between our message types and the OpenAI-style JSON that Groq speaks."""

from __future__ import annotations

import json
from typing import Any

from .client import LLMError
from .messages import ChatResponse, Message, ToolCall, ToolSpec, Usage


def message_to_wire(message: Message) -> dict[str, Any]:
    if message.role == "tool":
        return {"role": "tool", "tool_call_id": message.tool_call_id, "content": message.content}
    wire: dict[str, Any] = {"role": message.role, "content": message.content}
    if message.tool_calls:
        wire["content"] = message.content or None
        wire["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
            }
            for call in message.tool_calls
        ]
    return wire


def tool_to_wire(tool: ToolSpec) -> dict[str, Any]:
    function = {"name": tool.name, "description": tool.description, "parameters": tool.parameters}
    return {"type": "function", "function": function}


def _parse_tool_call(raw: dict[str, Any]) -> ToolCall:
    name = raw["function"]["name"]
    try:
        arguments = json.loads(raw["function"]["arguments"] or "{}")
    except json.JSONDecodeError as error:
        # Never guess at what the model meant: surface it so the caller can ask again.
        raise LLMError(f"Tool call {name!r} had arguments that are not valid JSON") from error
    if not isinstance(arguments, dict):
        raise LLMError(f"Tool call {name!r} arguments must be a JSON object")
    return ToolCall(id=raw["id"], name=name, arguments=arguments)


def parse_chat_response(body: dict[str, Any]) -> ChatResponse:
    try:
        raw = body["choices"][0]["message"]
        calls = tuple(_parse_tool_call(call) for call in raw.get("tool_calls") or [])
    except (KeyError, IndexError, TypeError) as error:
        raise LLMError("Unexpected response shape from the model API") from error
    usage = body.get("usage") or {}
    return ChatResponse(
        message=Message(role="assistant", content=raw.get("content") or "", tool_calls=calls),
        usage=Usage(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)),
        model=body.get("model", ""),
    )
