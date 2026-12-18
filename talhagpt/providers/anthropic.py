"""Streaming adapter for the Anthropic Messages API."""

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


class AnthropicProvider:
    API_VERSION = "2023-06-01"

    def __init__(
        self,
        model_name: str,
        api_key: str,
        base_url: str = "https://api.anthropic.com",
    ) -> None:
        if not model_name.strip():
            raise ValueError("Anthropic requires a model name.")
        if not api_key.strip():
            raise ValueError("ANTHROPIC_API_KEY is required for the Anthropic provider.")

        self.model_name = model_name
        self.api_key = api_key.strip()
        self.base_url = base_url.rstrip("/")

    def stream(
        self,
        messages: list[dict],
        tools: list[dict],
        options: dict,
    ) -> Iterator[ProviderChunk]:
        system, conversation = self._serialize_messages(messages)
        payload = {
            "model": self.model_name,
            "messages": conversation,
            "max_tokens": options.get("num_predict", 1024),
            "stream": True,
        }
        if system:
            payload["system"] = system
        if tools:
            payload["tools"] = self._serialize_tools(tools)

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
        }
        tool_blocks: dict[int, dict] = {}
        endpoint = self._endpoint()
        with open_sse_response(
            endpoint,
            headers,
            payload,
            "Anthropic",
        ) as response:
            for data in iter_sse_data(response):
                try:
                    event = json.loads(data)
                except json.JSONDecodeError as error:
                    raise ProviderError(
                        "Anthropic returned invalid streaming data."
                    ) from error

                event_type = event.get("type")
                if event_type == "error":
                    raise ProviderError("Anthropic returned a streaming error.")
                if event_type == "content_block_start":
                    block = event.get("content_block") or {}
                    if block.get("type") == "tool_use":
                        tool_blocks[event["index"]] = {
                            "id": block.get("id", ""),
                            "name": block.get("name", ""),
                            "input": block.get("input") or {},
                            "partial_json": "",
                        }
                elif event_type == "content_block_delta":
                    delta = event.get("delta") or {}
                    if delta.get("type") == "text_delta":
                        text = delta.get("text") or ""
                        if text:
                            yield ProviderChunk(content=text)
                    elif delta.get("type") == "input_json_delta":
                        block = tool_blocks.get(event.get("index"))
                        if block is not None:
                            block["partial_json"] += delta.get("partial_json") or ""

        if tool_blocks:
            yield ProviderChunk(
                tool_calls=self._finish_tool_calls(tool_blocks)
            )

    def _endpoint(self) -> str:
        if self.base_url.endswith("/v1"):
            return f"{self.base_url}/messages"
        return f"{self.base_url}/v1/messages"

    @staticmethod
    def _serialize_messages(messages: list[dict]) -> tuple[str, list[dict]]:
        system_parts = [
            str(message.get("content") or "")
            for message in messages
            if message.get("role") == "system"
        ]
        conversation = []
        index = 0
        while index < len(messages):
            message = messages[index]
            role = message.get("role")
            if role == "system":
                index += 1
                continue
            if role == "tool":
                results = []
                while index < len(messages) and messages[index].get("role") == "tool":
                    tool_message = messages[index]
                    results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_message.get("tool_call_id", ""),
                            "content": tool_message.get("content", ""),
                        }
                    )
                    index += 1
                AnthropicProvider._append_message(conversation, "user", results)
                continue
            if role == "assistant" and message.get("tool_calls"):
                blocks = []
                if message.get("content"):
                    blocks.append({"type": "text", "text": message["content"]})
                for call in message["tool_calls"]:
                    blocks.append(
                        {
                            "type": "tool_use",
                            "id": call["id"],
                            "name": call["name"],
                            "input": call["arguments"],
                        }
                    )
                AnthropicProvider._append_message(conversation, "assistant", blocks)
            else:
                target_role = "assistant" if role == "assistant" else "user"
                AnthropicProvider._append_message(
                    conversation,
                    target_role,
                    str(message.get("content") or ""),
                )
            index += 1

        return "\n\n".join(part for part in system_parts if part), conversation

    @staticmethod
    def _append_message(conversation: list[dict], role: str, content) -> None:
        if conversation and conversation[-1]["role"] == role:
            previous = conversation[-1]["content"]
            if isinstance(previous, list) and isinstance(content, list):
                previous.extend(content)
            elif isinstance(previous, list):
                previous.append({"type": "text", "text": content})
            elif isinstance(content, list):
                conversation[-1]["content"] = [
                    {"type": "text", "text": previous},
                    *content,
                ]
            else:
                conversation[-1]["content"] = f"{previous}\n\n{content}"
            return
        conversation.append({"role": role, "content": content})

    @staticmethod
    def _serialize_tools(tools: list[dict]) -> list[dict]:
        return [
            {
                "name": tool["function"]["name"],
                "description": tool["function"].get("description", ""),
                "input_schema": tool["function"].get("parameters", {}),
            }
            for tool in tools
        ]

    @staticmethod
    def _finish_tool_calls(blocks: dict[int, dict]) -> list[ToolCall]:
        calls = []
        for index in sorted(blocks):
            block = blocks[index]
            if not block["name"]:
                raise ProviderError("Anthropic returned a tool call without a name.")
            raw_arguments = block["partial_json"]
            if not raw_arguments:
                raw_arguments = block["input"]
            calls.append(
                ToolCall(
                    id=block["id"] or str(uuid4()),
                    name=block["name"],
                    arguments=parse_tool_arguments(raw_arguments),
                )
            )
        return calls
