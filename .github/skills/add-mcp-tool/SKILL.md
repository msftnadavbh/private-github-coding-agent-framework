---
name: add-mcp-tool
description: Guide for adding new tools to the Azure Pricing MCP Server. Use this when asked to add a new tool, capability, or feature to the MCP server in this repository.
---

# Adding a New Tool to AzurePricingMCP

This MCP server follows a strict layered architecture. Every new tool requires changes across 7 files in a specific order. Follow this pattern exactly.

## Architecture Overview

```
Tool definition → Handler method → Service logic → Formatter → Model → Server dispatch → Tests
```

## Step 1: Define the Tool — `src/azure_pricing_mcp/tools.py`

Add a new `Tool()` entry to the list returned by `get_tool_definitions()`.

**Pattern:**
```python
Tool(
    name="azure_<tool_name>",
    description="<Clear one-line description of what this tool does>",
    inputSchema={
        "type": "object",
        "properties": {
            "<param_name>": {
                "type": "<string|integer|number|boolean|array>",
                "description": "<What this parameter does>",
            },
        },
        "required": ["<required_params>"],
    },
),
```

**Rules:**
- Tool names use `snake_case` with an `azure_` prefix (unless it's a non-Azure tool like `spot_eviction_rates`)
- Every property needs a `"description"` — this is what LLM clients read
- Add `"default"` values where sensible
- Keep descriptions concise but specific — mention valid values and formats

## Step 2: Add Service Logic — `src/azure_pricing_mcp/services/`

Create a new service file or add a method to an existing service.

**Pattern for a new service:**
```python
# src/azure_pricing_mcp/services/<service_name>.py
"""<Service description>."""

from typing import Any
from ..client import AzurePricingClient

class <ServiceName>Service:
    """<What this service does>."""

    def __init__(self, client: AzurePricingClient | None = None) -> None:
        self._client = client

    async def <method_name>(self, **kwargs: Any) -> dict[str, Any]:
        """<What this method does>.

        Args:
            <document each param>

        Returns:
            Dict with results keyed for the formatter.
        """
        # Implementation here
        return {"items": [...], "metadata": {...}}
```

**Rules:**
- Service methods are always `async`
- Return `dict[str, Any]` — the handler unpacks this for the formatter
- Export new services from `src/azure_pricing_mcp/services/__init__.py`
- Use `AzurePricingClient` for Azure Retail Prices API calls (base URL: `https://prices.azure.com/api/retail/prices`)

## Step 3: Add Data Models — `src/azure_pricing_mcp/models.py`

Add `@dataclass` classes for any new structured data.

**Pattern:**
```python
@dataclass
class <ModelName>:
    """<What this model represents>."""

    field_name: str
    numeric_field: float
    optional_field: str | None = None
```

**Rules:**
- Use `@dataclass`, not Pydantic
- Use `str | None` union syntax (not `Optional`)
- Add `@classmethod from_api_response(cls, item: dict) -> Self` if parsing API data

## Step 4: Add Formatter — `src/azure_pricing_mcp/formatters.py`

Add a `format_<tool_name>_response()` function.

**Pattern:**
```python
def format_<tool_name>_response(result: dict[str, Any]) -> str:
    """Format the <tool_name> response for display."""
    items = result.get("items", [])
    if not items:
        return "No results found."

    formatted_items = []
    for item in items:
        formatted_items.append({
            "key": item.get("field"),
            # ... map fields
        })

    return json.dumps({"results": formatted_items, "count": len(items)}, indent=2)
```

**Rules:**
- Always return a `str` (JSON-encoded or plain text)
- Handle the empty case gracefully
- Include a count or summary at the top level
- Import the new formatter in `handlers.py`

## Step 5: Add Handler — `src/azure_pricing_mcp/handlers.py`

Add a `handle_<tool_name>()` method to the `ToolHandlers` class.

**Pattern (with discount support):**
```python
async def handle_<tool_name>(self, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle <tool_name> tool calls."""
    discount_pct, discount_specified, used_default = self._resolve_discount(arguments)

    result = await self._pricing_service.<method_name>(**arguments)
    self._attach_discount_metadata(result, discount_pct, discount_specified, used_default)

    response_text = format_<tool_name>_response(result)
    return [TextContent(type="text", text=response_text)]
```

**Pattern (without discount support):**
```python
async def handle_<tool_name>(self, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle <tool_name> tool calls."""
    result = await self._<service>.<method_name>(**arguments)
    response_text = format_<tool_name>_response(result)
    return [TextContent(type="text", text=response_text)]
```

**Rules:**
- Always return `list[TextContent]`
- Use `_resolve_discount()` only if the tool shows prices
- If the service needs lazy init, follow the `_get_spot_service()` pattern

## Step 6: Register Dispatch — `src/azure_pricing_mcp/server.py`

Add an `elif` branch in `_register_tool_handlers()` inside `handle_call_tool()`.

**Pattern:**
```python
elif name == "azure_<tool_name>":
    return await handlers.handle_<tool_name>(arguments)
```

**Rules:**
- The `name` string must exactly match the `name` in the `Tool()` definition from Step 1
- Add the branch before the `else: Unknown tool` clause
- Keep the dispatch in the same order as `get_tool_definitions()`

## Step 7: Add Tests — `tests/test_<feature>.py`

**Pattern:**
```python
"""Tests for <tool_name> tool."""

import pytest
from unittest.mock import AsyncMock, patch

from azure_pricing_mcp.handlers import ToolHandlers
from azure_pricing_mcp.services import PricingService
from azure_pricing_mcp.services import SKUService


@pytest.fixture
def mock_pricing_service():
    return AsyncMock(spec=PricingService)

@pytest.fixture
def mock_sku_service():
    return AsyncMock(spec=SKUService)

@pytest.fixture
def handlers(mock_pricing_service, mock_sku_service):
    return ToolHandlers(mock_pricing_service, mock_sku_service)


class TestToolName:
    """Tests for <tool_name>."""

    @pytest.mark.asyncio
    async def test_<happy_path>(self, handlers, mock_pricing_service):
        mock_pricing_service.<method>.return_value = {
            "items": [{"field": "value"}]
        }
        result = await handlers.handle_<tool_name>({"param": "value"})
        assert len(result) == 1
        assert "value" in result[0].text

    @pytest.mark.asyncio
    async def test_<empty_result>(self, handlers, mock_pricing_service):
        mock_pricing_service.<method>.return_value = {"items": []}
        result = await handlers.handle_<tool_name>({"param": "value"})
        assert "No results" in result[0].text
```

**Rules:**
- Use `pytest` and `pytest-asyncio`
- Mock all external calls — tests must run offline
- At minimum: one happy-path test, one empty-result test, one invalid-input test
- Run `pytest tests/test_<feature>.py -v` to verify

## Validation Checklist

After completing all steps, run the validation script:

```bash
python .github/skills/add-mcp-tool/scripts/validate_tool.py <tool_name>
```

This checks that the tool name appears in all 7 required files.

## Quick Reference: Existing Patterns

| Tool | Service | Handler | Formatter |
|------|---------|---------|-----------|
| `azure_price_search` | `PricingService.search_prices()` | `handle_price_search()` | `format_price_search_response()` |
| `azure_cost_estimate` | `PricingService.estimate_costs()` | `handle_cost_estimate()` | `format_cost_estimate_response()` |
| `spot_eviction_rates` | `SpotService.get_eviction_rates()` | `handle_spot_eviction_rates()` | `format_spot_eviction_rates_response()` |
| `find_orphaned_resources` | `OrphanedResourcesService.find_orphaned()` | `handle_find_orphaned_resources()` | `format_orphaned_resources_response()` |
| `azure_ptu_sizing` | `PTUService.calculate_sizing()` | `handle_ptu_sizing()` | `format_ptu_sizing_response()` |
