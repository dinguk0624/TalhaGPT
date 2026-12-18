import json
from types import SimpleNamespace

import pytest

from talhagpt.providers.anthropic import AnthropicProvider
from talhagpt.providers.base import ProviderChunk, ProviderError, ToolCall
from talhagpt.providers.factory import create_provider
from talhagpt.providers.ollama import OllamaProvider
from talhagpt.providers.openai_compatible import OpenAICompatibleProvider


class FakeResponse:
    ok = True
    status_code = 200

    def __init__(self, events):
        self.events = events
        self.closed = False

    def iter_lines(self, decode_unicode=True):
        yield from (f"data: {json.dumps(event)}" for event in self.events)
        if self.events and self.events[0].get("choices") is not None:
            yield "data: [DONE]"

    def close(self):
        self.closed = True


def test_openai_compatible_stream_normalizes_content_and_fragmented_tool_call(
    monkeypatch,
):
    response = FakeResponse(
        [
            {"choices": [{"delta": {"content": "Checking "}}]},
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call-1",
                                    "function": {
                                        "name": "get_weather",
                                        "arguments": '{"city":',
                                    },
                                }
                            ]
                        }
                    }
                ]
            },
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "function": {"arguments": '"Ankara"}'},
                                }
                            ]
                        }
                    }
                ]
            },
        ]
    )
    monkeypatch.setattr(
        "talhagpt.providers.base.requests.post", lambda *args, **kwargs: response
    )
    provider = OpenAICompatibleProvider(
        model_name="test-model",
        base_url="http://localhost:1234/v1",
    )

    chunks = list(provider.stream([], [], {}))

    assert chunks == [
        ProviderChunk(content="Checking "),
        ProviderChunk(
            tool_calls=[
                ToolCall(
                    id="call-1",
                    name="get_weather",
                    arguments={"city": "Ankara"},
                )
            ]
        ),
    ]
    assert response.closed


def test_openai_compatible_rejects_malformed_tool_arguments(monkeypatch):
    response = FakeResponse(
        [
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "function": {
                                        "name": "get_weather",
                                        "arguments": "{bad",
                                    },
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    )
    monkeypatch.setattr(
        "talhagpt.providers.base.requests.post", lambda *args, **kwargs: response
    )
    provider = OpenAICompatibleProvider("test-model", "http://localhost/v1")

    with pytest.raises(ProviderError, match="invalid tool arguments"):
        list(provider.stream([], [], {}))


def test_anthropic_stream_normalizes_tool_use_and_serializes_tool_results(
    monkeypatch,
):
    response = FakeResponse(
        [
            {
                "type": "content_block_start",
                "index": 1,
                "content_block": {
                    "type": "tool_use",
                    "id": "tool-1",
                    "name": "get_weather",
                    "input": {},
                },
            },
            {
                "type": "content_block_delta",
                "index": 1,
                "delta": {
                    "type": "input_json_delta",
                    "partial_json": '{"city":"Ankara"}',
                },
            },
            {"type": "content_block_stop", "index": 1},
        ]
    )
    monkeypatch.setattr(
        "talhagpt.providers.base.requests.post", lambda *args, **kwargs: response
    )
    provider = AnthropicProvider(
        model_name="test-model",
        api_key="test-key",
    )
    messages = [
        {"role": "system", "content": "system prompt"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "tool-1",
                    "name": "get_weather",
                    "arguments": {"city": "Ankara"},
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "tool-1",
            "content": "Sunny",
        },
    ]

    chunks = list(provider.stream(messages, [], {}))

    assert chunks == [
        ProviderChunk(
            tool_calls=[
                ToolCall(
                    id="tool-1",
                    name="get_weather",
                    arguments={"city": "Ankara"},
                )
            ]
        )
    ]
    system, serialized = provider._serialize_messages(messages)
    assert system == "system prompt"
    assert serialized == [
        {
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "tool-1",
                    "name": "get_weather",
                    "input": {"city": "Ankara"},
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "tool-1",
                    "content": "Sunny",
                }
            ],
        },
    ]


def test_ollama_adapter_normalizes_tool_calls():
    class Client:
        def chat(self, **request):
            assert request["model"] == "test-model"
            assert request["messages"] == [{"role": "user", "content": "weather"}]
            yield SimpleNamespace(
                message=SimpleNamespace(
                    content="",
                    thinking="",
                    tool_calls=[
                        SimpleNamespace(
                            function=SimpleNamespace(
                                name="get_weather",
                                arguments='{"city":"Ankara"}',
                            )
                        )
                    ],
                )
            )

    chunks = list(
        OllamaProvider(model_name="test-model", client=Client()).stream(
            [{"role": "user", "content": "weather"}],
            [],
            {},
        )
    )

    assert len(chunks) == 1
    assert chunks[0].tool_calls[0].name == "get_weather"
    assert chunks[0].tool_calls[0].arguments == {"city": "Ankara"}


def test_factory_supports_claude_alias(monkeypatch):
    monkeypatch.setattr("talhagpt.providers.factory.ANTHROPIC_API_KEY", "test-key")

    provider = create_provider("claude", "test-model")

    assert isinstance(provider, AnthropicProvider)
    assert provider.model_name == "test-model"


def test_openai_factory_uses_openai_chat_completions(monkeypatch):
    monkeypatch.setattr("talhagpt.providers.factory.OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(
        "talhagpt.providers.factory.OPENAI_BASE_URL",
        "https://api.openai.com/v1",
    )
    response = FakeResponse([{"choices": [{"delta": {}}]}])
    request = {}

    def fake_post(url, **kwargs):
        request["url"] = url
        request.update(kwargs)
        return response

    monkeypatch.setattr("talhagpt.providers.base.requests.post", fake_post)
    provider = create_provider("openai", "test-model")

    list(provider.stream([], [], {"num_predict": 42}))

    assert request["url"] == "https://api.openai.com/v1/chat/completions"
    assert request["headers"]["Authorization"] == "Bearer test-key"
    assert request["json"]["max_completion_tokens"] == 42


def test_agent_uses_normalized_tool_call_history():
    from talhagpt.core.agent import Agent

    class Provider:
        def __init__(self):
            self.messages = []
            self.responses = [
                [
                    ProviderChunk(
                        tool_calls=[
                            ToolCall(
                                id="call-1",
                                name="read_file",
                                arguments={"path": "README.md"},
                            )
                        ]
                    )
                ],
                [ProviderChunk(content="File read.")],
            ]

        def stream(self, messages, tools, options):
            self.messages.append([dict(message) for message in messages])
            yield from self.responses.pop(0)

    class Registry:
        def get_schemas(self):
            return []

        def has(self, name):
            return name == "read_file"

        def execute(self, name, arguments):
            return "README contents"

    provider = Provider()
    agent = Agent("test-model", Registry(), max_steps=2, provider=provider)

    assert agent.run([{"role": "user", "content": "read_file README.md"}]) == "File read."
    assert provider.messages[1][-2]["tool_calls"] == [
        {
            "id": "call-1",
            "name": "read_file",
            "arguments": {"path": "README.md"},
        }
    ]
    assert provider.messages[1][-1]["tool_call_id"] == "call-1"
