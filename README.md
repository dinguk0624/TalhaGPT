# TalhaGPT

> **A terminal AI assistant with support for Ollama, OpenAI, Anthropic, and OpenAI-compatible model servers.**

TalhaGPT is a local, terminal-based AI assistant with an agent loop, tool calling, persistent memory, retrieval-augmented generation (RAG), web access, streaming responses, optional image generation, vision support, and optional text-to-speech.

Ollama and Qwen3:8B remain the default local setup. Choose a hosted provider
or an OpenAI-compatible local server through environment configuration without
changing TalhaGPT's agent tools, memory, or terminal interface.

[![CI/CD](https://github.com/dinguk0624/TalhaGPT/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/dinguk0624/TalhaGPT/actions/workflows/ci-cd.yml)

## Features

- Model providers: [Ollama](https://ollama.com/), OpenAI, Anthropic, and OpenAI-compatible servers
- Streaming assistant responses
- Persistent conversation memory and multiple sessions
- ChromaDB and Sentence Transformers-based RAG
- Agent-based tool calling with per-tool permissions
- Local file reading and directory browsing
- Web search and web page retrieval
- Weather and system resource information
- Optional image generation and vision analysis
- Optional text-to-speech
- Automated tests and GitHub Actions CI/CD

## Architecture

TalhaGPT separates its agent core, tools, services, and shared infrastructure
while retaining the existing terminal interface. See
[docs/architecture.md](docs/architecture.md) for package boundaries, error
handling conventions, and guidance for adding features.

## Available tools

| Tool | Description |
|---|---|
| `get_weather` | Get weather information |
| `get_system_status` | Inspect CPU, memory, and system resources |
| `save_note` | Save a persistent note |
| `launch_app` | Launch an allowed local application |
| `read_file` | Read a local text-based file |
| `list_directory` | List files in a directory |
| `add_document_to_memory` | Index a document for RAG search |
| `search_memory` | Search saved memories semantically |
| `generate_image` | Generate an image when configured |
| `web_search` | Search the web |
| `fetch_web_page` | Retrieve the contents of a web page |
| `capture_screen` | Capture the local screen when supported |
| `analyze_image` | Analyze an image with the configured vision model |

## Requirements

### Native installation

- Python 3.11 or newer
- Ollama for local chat inference and vision features
- At least one Ollama model when using Ollama:
  - `qwen3:8b` for text conversations
  - `llava` for vision features
- Git

### Docker installation

- Docker Engine
- Docker Compose v2
- Enough disk space for Python dependencies and Ollama models

## Installation

### Windows, macOS, and Linux

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/dinguk0624/TalhaGPT.git
cd TalhaGPT
python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the default local provider, install Ollama from
[ollama.com/download](https://ollama.com/download), then download the recommended models:

```bash
ollama pull qwen3:8b
ollama pull llava
```

Create a local configuration file and start TalhaGPT:

```bash
cp .env.example .env
python main.py
```

On Windows, use `copy .env.example .env` in Command Prompt or copy the file manually in PowerShell.
From the repository root, you can also start TalhaGPT with `python -m talhagpt`.

### Docker Compose

Docker Compose starts both TalhaGPT and Ollama. The named volumes preserve models, conversations, RAG data, screenshots, and generated images across container recreation.

```bash
cp .env.example .env
docker compose up -d ollama
docker compose run --rm ollama ollama pull qwen3:8b
docker compose run --rm ollama ollama pull llava
docker compose run --rm talhGPT
```

The Compose network exposes Ollama to TalhaGPT at `http://ollama:11434`. Keep this value for `OLLAMA_HOST` inside the container; `localhost` would refer to the TalhaGPT container itself.

To stop the services:

```bash
docker compose down
```

To remove the services and all named volumes, including downloaded models and stored memory:

```bash
docker compose down -v
```

> **Warning:** `docker compose down -v` permanently deletes the Docker-managed application data and Ollama models.

The default Compose configuration is CPU-compatible. GPU acceleration requires compatible host hardware and Docker runtime configuration.

## Configuration

Copy `.env.example` to `.env` and adjust the values for your environment:

| Variable | Default | Description |
|---|---|---|
| `AI_PROVIDER` | `ollama` | `ollama`, `openai`, `anthropic`/`claude`, or `openai_compatible` |
| `MODEL_NAME` | `qwen3:8b` for Ollama | Model ID accepted by the selected provider |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama URL; Compose overrides this to `http://ollama:11434` |
| `OPENAI_API_KEY` | empty | Required when `AI_PROVIDER=openai` |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI API base URL |
| `ANTHROPIC_API_KEY` | empty | Required when `AI_PROVIDER=anthropic` or `claude` |
| `ANTHROPIC_BASE_URL` | `https://api.anthropic.com` | Anthropic API base URL |
| `OPENAI_COMPATIBLE_BASE_URL` | empty | Required for an OpenAI-compatible server |
| `OPENAI_COMPATIBLE_API_KEY` | empty | Optional key for an OpenAI-compatible server |
| `VISION_MODEL` | `llava` | Ollama model used for image analysis, independently of chat provider |
| `ENABLE_VOICE` | `False` | Enable startup text-to-speech |
| `TTS_LANGUAGE` | `tr` | Language used by text-to-speech |
| `REQUIRE_TOOL_CONFIRM` | `True` | Ask before running sensitive tools |
| `USER_ADDRESS` | empty | Optional preferred name or form of address |

Set `MODEL_NAME` to a model available to the chosen provider. For example:

```dotenv
# OpenAI
AI_PROVIDER=openai
MODEL_NAME=<your-openai-model>
OPENAI_API_KEY=<your-api-key>

# Anthropic (use this block instead of the OpenAI block)
AI_PROVIDER=anthropic
MODEL_NAME=<your-anthropic-model>
ANTHROPIC_API_KEY=<your-api-key>

# Local OpenAI-compatible server, such as LM Studio or vLLM
AI_PROVIDER=openai_compatible
MODEL_NAME=<server-model-id>
OPENAI_COMPATIBLE_BASE_URL=http://localhost:1234/v1
```

Chat requests use the selected provider; image analysis continues to use the
Ollama `VISION_MODEL` at `OLLAMA_HOST`. The OpenAI-compatible adapter targets
the Chat Completions `/chat/completions` endpoint.

Do not commit `.env` or API keys to the repository. The `.gitignore` file is configured to exclude local environment and runtime data.

## Interactive commands

During a conversation, use:

| Command | Description |
|---|---|
| `/help` | Show available commands |
| `/status` | Show provider, model, session, and memory information |
| `/tools` | List registered tools |
| `/permissions` | Show tool permission policies |
| `/allow <tool>` | Always allow a tool |
| `/ask <tool>` | Ask for confirmation before using a tool |
| `/deny <tool>` | Deny a tool |
| `/sessions` | List conversation sessions |
| `/new [title]` | Create a new session |
| `/switch <id>` | Switch to another session |
| `/clear` | Clear the current session memory |
| `q`, `exit`, or `quit` | Exit TalhaGPT |

By default, application launch, screen/image processing, local file reads and indexing, and web search/page retrieval require confirmation. `REQUIRE_TOOL_CONFIRM=True` (the default) enables interactive approval; when it is disabled, tools with an `ask` policy are denied unless explicitly allowed with `/allow <tool>`. Use `/deny <tool>` to block a tool.

## Testing

Install the test dependencies and run the test suite:

```bash
python -m pip install -r requirements-test.txt
python -m pytest -q
```

The GitHub Actions workflow also runs the tests on Python 3.11 and 3.12. Successful pushes to `main` build and publish a Docker image to GitHub Container Registry:

```text
ghcr.io/dinguk0624/talhagpt:latest
ghcr.io/dinguk0624/talhagpt:<short-commit-sha>
```

## Privacy and security

TalhaGPT is designed to run locally. Conversation memory and the vector database remain on the machine or Docker volumes where the application runs. Web search, page retrieval, and weather tools require network access. Review tool permissions before enabling actions that interact with the local system.

Never commit secrets, tokens, private documents, or `.env` files. See [SECURITY.md](SECURITY.md) for security guidance.

## Project structure

```text
.
├── talhagpt/
│   ├── cli.py            # Application wiring and terminal commands
│   ├── config.py         # Environment-backed settings
│   ├── core/             # Agent loop and tool registry
│   ├── infrastructure/   # Logging and safe path handling
│   ├── services/         # Memory, sessions, permissions, and RAG
│   └── tools/            # Local and external tool integrations
├── tests/                # Automated tests
├── main.py               # Backward-compatible CLI entry point
├── Dockerfile            # TalhaGPT container image
├── docker-compose.yml    # TalhaGPT and Ollama services
└── requirements.txt      # Runtime dependencies
```

## Contributing

Issues and pull requests are welcome. Before opening a pull request, run the test suite locally and describe the change, configuration requirements, and any platform-specific limitations.

## License

TalhaGPT is released under the [MIT License](LICENSE).

## Web version

A web interface is available at [TalhaGPT Web Buddy](https://talha-gpt-web-buddy.lovable.app).
