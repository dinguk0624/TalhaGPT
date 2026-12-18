"""Streaming adapter for OpenAI Chat Completions and compatible APIs."""

from __future__ import annotations

import json
from collections.abc import Iterator
from uuid import uuid4

from .base import (
    ProviderChunk,
    ProviderError,
    ToolCall,
    iter_sse_data,
    open_sse_response,
    parse_tool_arguments,
)


class OpenAICompatibleProvider:
    def __init__(
        self,
        model_name: str,
        base_url: str,
        api_key: str = "",
        provider_name: str = "OpenAI-compatible",
    ) -> None:
        if not model_name.strip():
            raise ValueError(f"{provider_name} requires a model name.")
        if not base_url.strip():
            raise ValueError(f"{provider_name} requires an API base URL.")

        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.provider_name = provider_name

    def stream(
        self,
        messages: list[dict],
        tools: list[dict],
        options: dict,
    ) -> Iterator[ProviderChunk]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        token_limit_key = (
            "max_completion_tokens"
            if self.provider_name == "OpenAI"
            else "max_tokens"
        )
        payload = {
            "model": self.model_name,
            "messages": self._serialize_messages(messages),
            "stream": True,
            "temperature": options.get("temperature", 0.7),
            "top_p": options.get("top_p", 0.9),
        }
        payload[token_limit_key] = options.get("num_predict", 1024)
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        tool_fragments: dict[int, dict[str, str]] = {}
        endpoint = self._endpoint()
        with open_sse_response(
            endpoint,
            headers,
            payload,
            self.provider_name,
        ) as response:
            for data in iter_sse_data(response):
                if data == "[DONE]":
                    break
                try:
                    event = json.loads(data)
                except json.JSONDecodeError as error:
                    raise ProviderError(
                        f"{self.provider_name} returned invalid streaming data."
                    ) from error

                if "error" in event:
                    raise ProviderError(f"{self.provider_name} returned an error.")

                for choice in event.get("choices", []):
                    delta = choice.get("delta") or {}
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        yield ProviderChunk(content=content)
                    for tool_delta in delta.get("tool_calls", []):
                        self._append_tool_fragment(tool_fragments, tool_delta)

        if tool_fragments:
            yield ProviderChunk(
                tool_calls=self._finish_tool_calls(tool_fragments)
            )

    def _endpoint(self) -> str:
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return f"{self.base_url}/chat/completions"

    @staticmethod
    def _serialize_messages(messages: list[dict]) -> list[dict]:
        serialized = []
        for message in messages:
            role = message.get("role")
            if role == "tool":
                serialized.append(
                    {
                        "role": "tool",
                        "tool_call_id": message.get("tool_call_id", ""),
                        "content": message.get("content", ""),
                    }
                )
                continue

            item = {"role": role, "content": message.get("content") or ""}
            if role == "assistant" and message.get("tool_calls"):
                item["tool_calls"] = [
                    {
                        "id": call["id"],
                        "type": "function",
                        "function": {
                            "name": call["name"],
                            "arguments": json.dumps(call["arguments"]),
                        },
                    }
                    for call in message["tool_calls"]
                ]
            serialized.append(item)
        return serialized

    @staticmethod
    def _append_tool_fragment(
        fragments: dict[int, dict[str, str]],
        tool_delta: dict,
    ) -> None:
        index = tool_delta.get("index", 0)
        fragment = fragments.setdefault(
            index,
            {"id": "", "name": "", "arguments": ""},
        )
        if tool_delta.get("id"):
            fragment["id"] = tool_delta["id"]

        function = tool_delta.get("function") or {}
        fragment["name"] += function.get("name") or ""
        fragment["arguments"] += function.get("arguments") or ""

    @staticmethod
    def _finish_tool_calls(
        fragments: dict[int, dict[str, str]],
    ) -> list[ToolCall]:
        calls = []
        for index in sorted(fragments):
            fragment = fragments[index]
            name = fragment["name"]
            if not name:
                raise ProviderError("The provider returned a tool call without a name.")
            calls.append(
                ToolCall(
                    id=fragment["id"] or str(uuid4()),
                    name=name,
                    arguments=parse_tool_arguments(fragment["arguments"]),
                )
            )
        return calls
