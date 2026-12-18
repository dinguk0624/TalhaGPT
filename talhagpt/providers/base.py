"""Shared types and HTTP helpers for model providers."""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Protocol

import requests


class ProviderError(RuntimeError):
    """A model provider could not complete a request."""


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ProviderChunk:
    content: str = ""
    thinking: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class ModelProvider(Protocol):
    def stream(
        self,
        messages: list[dict],
        tools: list[dict],
        options: dict,
    ) -> Iterator[ProviderChunk]: ...


def parse_tool_arguments(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value or "{}")
        except json.JSONDecodeError as error:
            raise ProviderError("The provider returned invalid tool arguments.") from error
        if isinstance(parsed, dict):
            return parsed
    raise ProviderError("The provider returned invalid tool arguments.")


@contextmanager
def open_sse_response(
    url: str,
    headers: dict[str, str],
    payload: dict,
    provider_name: str,
) -> Iterator[requests.Response]:
    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            stream=True,
            timeout=(10, 120),
        )
    except requests.RequestException as error:
        raise ProviderError(f"{provider_name} could not be reached.") from error

    try:
        if not response.ok:
            raise ProviderError(
                f"{provider_name} request failed with HTTP {response.status_code}."
            )
        yield response
    finally:
        response.close()


def iter_sse_data(response: requests.Response) -> Iterator[str]:
    for raw_line in response.iter_lines(decode_unicode=True):
        if not raw_line:
            continue
        line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
        if line.startswith("data:"):
            yield line[5:].strip()
