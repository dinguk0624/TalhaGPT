# Architecture

TalhaGPT is a local terminal assistant, so its structure is intentionally
smaller than [Open WebUI](https://github.com/open-webui/open-webui). The
reference project separates its backend routers, models, retrieval, storage,
tools, and shared utilities. TalhaGPT applies that separation to its own
features; it does not copy Open WebUI code or introduce its web stack.

## Application packages

```text
talhagpt/
  cli.py                 # Startup wiring and terminal command handling
  __main__.py            # python -m talhagpt entry point
  config.py              # Environment-backed application settings and prompt
  core/                  # Agent loop and tool contracts
  infrastructure/        # Logging and safe project-path resolution
  providers/             # Ollama, OpenAI-compatible, and Anthropic model adapters
  services/              # Conversation memory, sessions, permissions, and RAG
  tools/                 # Tool adapters and tool catalog
main.py                  # Script entry point retained for existing installs
```

`cli.py` is the composition root: it creates services, registers tools, builds
the agent, and owns interactive commands. The agent depends on the tool
registry contract rather than individual integrations. Tool implementations
are adapters around local capabilities or external services; persistence and
retrieval remain in services. Shared filesystem safety and logging live in
infrastructure.

The agent consumes a normalized provider protocol and tool-call format.
Provider selection is configured with `AI_PROVIDER`; Ollama remains the local
default, while OpenAI, Anthropic, and OpenAI-compatible endpoints use shared
HTTP streaming adapters. Vision tools continue to use Ollama separately.

## Error handling

- Validate expected user/model input at the boundary and return a clear
  user-facing error without invoking the underlying operation.
- Log unexpected integration, persistence, and model failures with exception
  context; return a concise sanitized message to the user or model.
- Use a safe fallback only for recoverable startup failures; otherwise let the
  composition boundary log the failure and stop initialization.
- Do not swallow failed permission writes or report success when persistence
  failed.

## Extending the application

Add a tool implementation under `talhagpt/tools`, register it in
`talhagpt/tools/registry.py`, and declare its permission policy in
`talhagpt/services/permissions.py` when it needs confirmation. Keep stateful
behavior in `talhagpt/services`, and add focused tests under `tests/`.
