#!/usr/bin/env python3
"""Validate that a new MCP tool follows the 7-file architecture pattern.

Usage:
    python .github/skills/add-mcp-tool/scripts/validate_tool.py <tool_name>

Example:
    python .github/skills/add-mcp-tool/scripts/validate_tool.py azure_budget_estimate
"""

import re
import sys
from pathlib import Path

# Files that must reference the tool name
REQUIRED_FILES = {
    "tools.py": "src/azure_pricing_mcp/tools.py",
    "handlers.py": "src/azure_pricing_mcp/handlers.py",
    "formatters.py": "src/azure_pricing_mcp/formatters.py",
    "server.py": "src/azure_pricing_mcp/server.py",
}

# Files where a test should exist
TEST_DIR = "tests"


def check_file_contains(filepath: str, pattern: str) -> bool:
    """Check if a file contains the given pattern."""
    path = Path(filepath)
    if not path.exists():
        return False
    content = path.read_text()
    return bool(re.search(pattern, content))


def validate_tool(tool_name: str) -> list[str]:
    """Validate that a tool is properly wired across all required files.

    Returns a list of issues found. Empty list means all checks pass.
    """
    issues: list[str] = []

    # 1. Check tool definition in tools.py
    if not check_file_contains(REQUIRED_FILES["tools.py"], rf'name="{tool_name}"'):
        issues.append(f"tools.py: No Tool(name=\"{tool_name}\") definition found")

    # 2. Check handler method in handlers.py
    handler_name = f"handle_{tool_name.removeprefix('azure_')}"
    # Also try the full name as handler
    if not (
        check_file_contains(REQUIRED_FILES["handlers.py"], rf"async def handle_{tool_name}")
        or check_file_contains(REQUIRED_FILES["handlers.py"], rf"async def {handler_name}")
    ):
        issues.append(f"handlers.py: No handler method found (expected handle_{tool_name} or {handler_name})")

    # 3. Check formatter function in formatters.py
    if not (
        check_file_contains(REQUIRED_FILES["formatters.py"], rf"def format_{tool_name}")
        or check_file_contains(REQUIRED_FILES["formatters.py"], rf"def format_.*{tool_name.removeprefix('azure_')}")
    ):
        issues.append(f"formatters.py: No format function found for {tool_name}")

    # 4. Check dispatch in server.py
    if not check_file_contains(REQUIRED_FILES["server.py"], rf'name == "{tool_name}"'):
        issues.append(f"server.py: No dispatch route for \"{tool_name}\" in _register_tool_handlers()")

    # 5. Check test file exists
    test_pattern = tool_name.removeprefix("azure_")
    test_files = list(Path(TEST_DIR).glob(f"test_*{test_pattern}*"))
    if not test_files:
        # Also check for any test file that imports or references the handler
        found_test = False
        for test_file in Path(TEST_DIR).glob("test_*.py"):
            if check_file_contains(str(test_file), tool_name):
                found_test = True
                break
        if not found_test:
            issues.append(f"tests/: No test file found referencing {tool_name}")

    # 6. Check models.py if the tool has custom types
    # (This is a soft check - not all tools need new models)

    return issues


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python validate_tool.py <tool_name>")
        print("Example: python validate_tool.py azure_budget_estimate")
        sys.exit(1)

    tool_name = sys.argv[1]
    print(f"\nValidating tool: {tool_name}")
    print("=" * 50)

    issues = validate_tool(tool_name)

    if issues:
        print(f"\n FOUND {len(issues)} ISSUE(S):\n")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
        print(f"\nThe tool is not fully wired. Fix the issues above.")
        sys.exit(1)
    else:
        print(f"\n ALL CHECKS PASSED")
        print(f"Tool '{tool_name}' is properly registered across all required files.")
        sys.exit(0)


if __name__ == "__main__":
    main()
