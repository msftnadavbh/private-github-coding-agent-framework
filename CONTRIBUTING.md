# Contributing

Thank you for contributing to this project! This guide covers coding conventions, the testing workflow, and how to add new MCP tools.

## Development Setup

```bash
# Clone and install
git clone https://github.com/msftnadavbh/private-github-coding-agent-framework.git
cd private-github-coding-agent-framework
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Run all quality checks
python -m black src/ tests/
python -m ruff check src/ tests/
python -m mypy src/azure_pricing_mcp/ --ignore-missing-imports
python -m bandit -r src/ -ll
```

## Coding Conventions

- **Style:** PEP 8, formatted with `black` (line length 120)
- **Linting:** `ruff` for linting, `mypy` for type checking
- **Type hints:** Required for all function parameters and return values
- **Docstrings:** Required for all public functions and classes
- **Commit messages:** No emojis, no em-dashes. Use clear, descriptive messages.

## Testing

- Every new feature or bug fix must include corresponding tests in `tests/`
- Test file naming: `tests/test_<feature>.py`
- Use `pytest` with descriptive test function names (`test_valid_region_accepted`, not `test1`)
- One test per behavior — keep tests focused and independent
- Use `assert` statements, not `unittest` methods
- Mock external dependencies (HTTP calls, Azure APIs) — tests must run offline

## Branch Strategy

1. Never push directly to `main` — always create a feature branch
2. Branch naming: `feature/input-validation`, `fix/retry-logic`, etc.
3. Open a pull request to merge into `main`

## Adding a New MCP Tool

This MCP server follows a strict 7-file pattern for adding new tools. See the full guide in `.github/skills/add-mcp-tool/SKILL.md`.

**Quick summary — files to modify (in order):**

| # | File | What to add |
|---|---|---|
| 1 | `src/azure_pricing_mcp/tools.py` | New `Tool()` definition in `get_tool_definitions()` |
| 2 | `src/azure_pricing_mcp/handlers.py` | New handler method + dispatch entry in `handle_tool_call()` |
| 3 | `src/azure_pricing_mcp/services/<service>.py` | Business logic (new file or extend existing) |
| 4 | `src/azure_pricing_mcp/formatters.py` | New formatter function for human-readable output |
| 5 | `src/azure_pricing_mcp/models.py` | New dataclass(es) for the tool's data |
| 6 | `src/azure_pricing_mcp/server.py` | Import and register the new handler (if new service) |
| 7 | `tests/test_<feature>.py` | Unit tests with mocked HTTP calls |

You can validate your new tool follows the pattern by running:

```bash
python .github/skills/add-mcp-tool/scripts/validate_tool.py <tool_name>
```

## Security Rules

- Never write secrets, tokens, or API keys into source files
- Never use `subprocess.call(shell=True)`, `os.system()`, `eval()`, or `exec()`
- Never install packages not listed in `pyproject.toml`
- All new dependencies must be added to `pyproject.toml`

## Pre-commit Checklist

Before opening a PR, run all checks:

```bash
python -m black src/ tests/
python -m ruff check src/ tests/
python -m mypy src/azure_pricing_mcp/ --ignore-missing-imports
python -m bandit -r src/ -ll
python -m pytest tests/ -v --tb=short
```

All checks must pass.
