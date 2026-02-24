# Copilot Instructions

Guidelines for AI assistants working on this repository.

## Project Context

This repository is a **GitHub Coding Agent Framework** containing a Python MCP server (Azure Pricing). The repo contains:

- **`src/azure_pricing_mcp/`** — A Python MCP server for Azure pricing queries. Your tasks will involve adding features, fixing bugs, or refactoring code in this directory.
- **`tests/`** — Unit and integration tests for the MCP server. New features must include tests here.
- **`docs/`** — Architecture documentation. Do not modify unless the task explicitly asks for it.
- **`.github/`** — Workflows, templates, skills, and these instructions. Do not modify unless the task explicitly asks for it.

When you receive a task, it will typically ask you to modify source code in `src/azure_pricing_mcp/` and add tests in `tests/`. Focus on those directories.

## Before Committing

Always run these checks before committing any code changes:

```bash
# Format code
python -m black src/ tests/

# Lint code
python -m ruff check src/ tests/

# Type checking
python -m mypy src/azure_pricing_mcp/ --ignore-missing-imports

# Security scan
python -m bandit -r src/ -ll

# Run tests
python -m pytest tests/ -v --tb=short
```

All checks must pass before pushing.

## Branch Strategy

1. **Never push directly to main** - always create a new branch for changes
2. **Branch naming**: Use descriptive names like `feature/input-validation` or `fix/retry-logic`
3. **Create PRs**: After pushing a feature branch, create a pull request to merge into main

## Commit Messages

- No emojis in commit messages
- No em-dashes (use regular hyphens)
- Use clear, descriptive messages
- Format: `Short summary (50 chars or less)`

Example:
```
Add input validation to price search

- Validate service_name, region, and limit parameters
- Raise ValueError with descriptive messages
- Add unit tests for valid and invalid inputs
```

## Code Style

- Follow PEP 8 guidelines
- Add type hints for all function parameters and return values
- Include docstrings for public functions and classes
- Use `black` for formatting (line length 120)
- Use `ruff` for linting

## Testing

- Every new feature or bug fix must include corresponding tests in `tests/`
- Test file naming: `tests/test_<feature>.py`
- Use `pytest` with descriptive test function names (`test_valid_region_accepted`, not `test1`)
- One test per behavior - keep tests focused and independent
- Use `assert` statements, not `unittest` methods
- Mock external dependencies (HTTP calls, Azure APIs) - tests must run offline

## Security Rules

- Never write secrets, tokens, passwords, or API keys into source files
- Never add `subprocess.call(shell=True)` or `os.system()` calls
- Never use `eval()` or `exec()` on any input
- Never modify `.github/workflows/` files unless explicitly asked
- Never install packages not already listed in `pyproject.toml` without approval
- All new dependencies must be added to `pyproject.toml`, not installed ad-hoc via pip

## What NOT to Modify

Unless the task explicitly asks for it, do not change:

- `.github/workflows/` - workflow files
- `.github/COPILOT_INSTRUCTIONS.md` — these instructions
- `docs/` — architecture documentation
- `README.md` — repo overview
- `pyproject.toml` project metadata (name, version, description, URLs)

## Version Updates

When adding significant features:
1. Update version in `pyproject.toml`
2. Update version in `src/azure_pricing_mcp/__init__.py`
