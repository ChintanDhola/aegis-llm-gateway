# Contributing

Thanks for contributing to **Aegis LLM Gateway**!

## Development Setup

1. Create a virtual environment (Python 3.12 or newer recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Run the test suite:
   ```bash
   python -m pytest -v
   ```
3. Run Ruff linting (if installed):
   ```bash
   ruff check .
   ruff format --check .
   ```

## Pull Request Guidelines

- Keep PRs focused and small.
- Never commit `.env` files, API keys, or local `.db` files.
- Add or update unit/API tests in `tests/` for behavioral changes.
- Update `docs/` or `README.md` if configuration keys, routes, or dashboard panels change.
