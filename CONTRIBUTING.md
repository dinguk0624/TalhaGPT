# Contributing to TalhaGPT

Thanks for your interest in TalhaGPT.

## Development

1. Fork the repository and create a feature branch.
2. Create and activate a virtual environment.
3. Install the test dependencies with `python -m pip install -r requirements-test.txt`.
4. Make your changes and add focused tests for behavior changes.
5. Run `python -m pytest -q`.
6. Open a pull request with a clear description of the change.

## Guidelines

- Keep changes focused and easy to review.
- Keep code in the appropriate `talhagpt/core`, `talhagpt/tools`,
  `talhagpt/services`, or `talhagpt/infrastructure` package.
- Prefer small, testable modules and preserve the terminal interface unless a
  change explicitly calls for different behavior.
- Do not commit API keys, tokens, passwords, or private data.
- Add or update tests when changing core behavior.
- Keep tool permissions and local-system access conservative.
- Update relevant Markdown documentation when behavior or setup changes.

## Bug reports

Include:

- What you expected to happen.
- What actually happened.
- Steps to reproduce it.
- Relevant error output.
- Operating system, Python, Ollama, and model versions when relevant.
- Whether the issue occurs with `python main.py` or `python -m talhagpt`.
