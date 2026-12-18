"""Streaming adapter for locally hosted Ollama models."""

from __future__ import annotations

from collections.abc import Iterator
from uuid import uuid4

from ..config import MODEL_NAME, OLLAMA_HOST
from .base import ProviderChunk, ProviderError, ToolCall, parse_tool_arguments


class OllamaProvider:
    def __init__(
        self,
        host: str = OLLAMA_HOST,
        model_name: str = MODEL_NAME,
        client=None,
    ) -> None:
        if not model_name.strip():
            raise ValueError("Ollama requires a model name.")
        if client is None:
            import ollama

            client = ollama.Client(host=host)
        self.client = client
        self.model_name = model_name

    def stream(
        self,
        messages: list[dict],
        tools: list[dict],
        options: dict,
    ) -> Iterator[ProviderChunk]:
        request = {
            "model": self.model_name,
            "messages": self._serialize_messages(messages),
            "stream": True,
            "options": options,
            "keep_alive": "30m",
        }
        if tools:
            request["tools"] = tools

        for chunk in self.client.chat(**request):
            message = chunk.message
            tool_calls = self._normalize_tool_calls(
                getattr(message, "tool_calls", None) or []
            )
            yield ProviderChunk(
                content=getattr(message, "content", None) or "",
                thinking=getattr(message, "thinking", None) or "",
                tool_calls=tool_calls,
            )

    @staticmethod
    def _serialize_messages(messages: list[dict]) -> list[dict]:
        serialized = []
        for message in messages:
            item = {
                "role": message.get("role"),
                "content": message.get("content") or "",
            }
            if message.get("role") == "tool":
                item["tool_name"] = message.get("tool_name", "")
            if message.get("role") == "assistant" and message.get("tool_calls"):
                item["tool_calls"] = [
                    {
                        "function": {
                            "name": call["name"],
                            "arguments": call["arguments"],
                        }
                    }
                    for call in message["tool_calls"]
                ]
            serialized.append(item)
        return serialized

    @staticmethod
    def _normalize_tool_calls(calls) -> list[ToolCall]:
        normalized = []
        for call in calls:
            function = getattr(call, "function", None)
            name = getattr(function, "name", None)
            arguments = getattr(function, "arguments", None)
            if not name:
                raise ProviderError("Ollama returned a tool call without a name.")
            normalized.append(
                ToolCall(
                    id=str(uuid4()),
                    name=name,
                    arguments=parse_tool_arguments(arguments),
                )
            )
        return normalized
