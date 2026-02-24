# GitHub Coding Agent Framework

A production-ready framework for running **GitHub Copilot coding agent** (and partner agents **Claude** / **Codex**) on your repositories. Ships with a real Python MCP server (_Azure Pricing_) as the specimen codebase, plus all workflows, templates, agent skills, and configuration needed for autonomous coding sessions.

---

## Quick Start

```bash
# 1. Clone / fork this repo
git clone https://github.com/msftnadavbh/private-github-coding-agent-framework.git
cd private-github-coding-agent-framework

# 2. Install dependencies
pip install -e ".[dev]"

# 3. Run tests to verify
pytest tests/ -v
```

Then assign an issue to **Copilot** (or `@claude` / `@codex`) and watch the agent work.

---

## Architecture

The coding agent session runs in **two distinct phases** on the same runner:

```
Phase 1: copilot-setup-steps.yml          Phase 2: Agent's autonomous work
┌─────────────────────────────────┐       ┌──────────────────────────────────────┐
│ Defined in YAML. You control it.│       │ NOT in any YAML. Copilot controls it.│
│                                 │       │                                      │
│ 1. checkout repo                │       │ 1. Read COPILOT_INSTRUCTIONS.md      │
│ 2. setup python 3.11            │       │ 2. Explore codebase                  │
│ 3. pip install -e .[dev]        │  ───► │ 3. Edit source files                 │
│ 4. pytest (baseline)            │       │ 4. Run pytest, black, ruff, mypy     │
│ 5. ruff + mypy (baseline)       │       │ 5. Fix issues, iterate               │
│                                 │       │ 6. git push + open PR                │
│ ~1-2 minutes                    │       │ ~3-10 minutes                        │
└─────────────────────────────────┘       └──────────────────────────────────────┘
         Same runner pod. Same environment. Two different control planes.
```

**Phase 1** exists so that when Phase 2 begins, the agent doesn't waste time installing dependencies. The baseline test/lint run also gives the agent a "known good state" — it knows which tests were already passing before it started.

### Runner Routing

The `runs-on` label in `.github/workflows/copilot-setup-steps.yml` determines where the agent runs:

| Configuration | `runs-on` value | Use case |
|---|---|---|
| **GitHub-hosted** (default) | `ubuntu-latest` | Quick start, no infrastructure needed |
| **Self-hosted (ARC on AKS)** | `arc-copilot-agent` (or your label) | Private networking, custom images, cost control |

```
Workflow (runs-on: ubuntu-latest)
   └──▶ GitHub Actions Service
          └──▶ GitHub-hosted runner (ephemeral)
                 └──▶ Setup steps → Agent work → PR
```

> To switch to a self-hosted runner, change `runs-on` in the workflow to match your ARC runner scale set Helm release name.

### Partner Agents

GitHub supports partner coding agents alongside the default Copilot agent. All three share the same `copilot-setup-steps.yml` and runner:

| Agent | How to invoke | AI model runs at |
|---|---|---|
| **Copilot** (default) | Assign issue to `copilot` | GitHub-side |
| **Claude** | Assign issue to `@claude` | Anthropic |
| **Codex** | Assign issue to `@codex` | OpenAI |

Enable partner agents at **Settings → Copilot → Coding agent → Partner Agents**.

> See [docs/architecture.md](docs/architecture.md) for the full architecture breakdown with Mermaid sequence diagrams, network flow, egress requirements, and component details.

---

## Repository Structure

### Source Code (Specimen Codebase)

| Path | Description |
|---|---|
| `src/azure_pricing_mcp/` | Python MCP server — the codebase agents modify during sessions |
| `tests/` | Unit and integration tests (`pytest`) |
| `pyproject.toml` | Project config with `[dev]` extras (black, ruff, mypy, bandit, pytest) |

### Agent Configuration

| Path | Purpose |
|---|---|
| `.github/workflows/copilot-setup-steps.yml` | Phase 1 environment setup (default: `runs-on: ubuntu-latest`) |
| `.github/COPILOT_INSTRUCTIONS.md` | Project rules the agent reads before every session |
| `.github/skills/add-mcp-tool/` | Agent Skill: teaches Copilot the 7-file pattern for adding new MCP tools |
| `.github/ISSUE_TEMPLATE/01-coding-agent-task.md` | Issue template with structured acceptance criteria |
| `.github/PULL_REQUEST_TEMPLATE.md` | PR template with testing/lint checklist |

### Documentation

| Document | Description |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Full architecture: two-phase model, sequence diagrams, network flow, egress requirements |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to add new MCP tools, coding conventions, testing guide |

---

## The MCP Server (Azure Pricing)

The included specimen codebase is a fully functional MCP server with **14 tools** for querying Azure pricing information:

| Tool | Auth | Description |
|---|:---:|---|
| `azure_price_search` | — | Search Azure retail prices with filters |
| `azure_price_compare` | — | Compare prices across regions/SKUs |
| `azure_cost_estimate` | — | Estimate costs based on usage patterns |
| `azure_discover_skus` | — | List available SKUs for a service |
| `azure_sku_discovery` | — | Fuzzy-match SKU search |
| `azure_region_recommend` | — | Find cheapest regions |
| `azure_ri_pricing` | — | Reserved Instance savings analysis |
| `get_customer_discount` | — | Customer discount info |
| `spot_eviction_rates` | ✓ | Spot VM eviction rates |
| `spot_price_history` | ✓ | Spot VM price history |
| `simulate_eviction` | ✓ | Trigger Spot VM eviction test |
| `find_orphaned_resources` | ✓ | Detect orphaned Azure resources with cost |
| `azure_ptu_sizing` | — | PTU sizing for Azure OpenAI deployments |

**Features:** Dual transport (stdio + HTTP/SSE), retry with exponential backoff, VM retirement warnings, fuzzy service name matching, discount application, Spot VM integration via Azure Resource Graph.

### Running the MCP Server

```bash
# stdio mode (default — for Claude Desktop, VS Code, etc.)
azure-pricing-mcp

# HTTP/SSE mode (for web clients)
AZURE_MCP_TRANSPORT=http azure-pricing-mcp
```

### MCP Client Configuration

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "azure-pricing": {
      "command": "azure-pricing-mcp",
      "args": []
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`):
```json
{
  "servers": {
    "azure-pricing": {
      "type": "stdio",
      "command": "azure-pricing-mcp"
    }
  }
}
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `AZURE_MCP_TRANSPORT` | `stdio` | Transport mode: `stdio` or `http` |
| `AZURE_MCP_HTTP_PORT` | `8080` | Port for HTTP/SSE transport |
| `AZURE_MCP_HTTP_HOST` | `0.0.0.0` | Host for HTTP/SSE transport |
| `AZURE_PRICING_API_URL` | _(built-in)_ | Override Azure Retail Prices API URL |
| `AZURE_BYPASS_SSL` | `false` | Skip SSL verification (dev only) |

Tools marked with ✓ (auth required) need Azure credentials via `DefaultAzureCredential` (e.g., `az login`, managed identity, or service principal environment variables).

---

## Customizing for Your Own Codebase

This framework is designed to be adapted. To swap the specimen codebase for your own project:

1. **Replace `src/` and `tests/`** with your project's source code and tests
2. **Update `pyproject.toml`** with your project's name, dependencies, and entry points
3. **Edit `.github/COPILOT_INSTRUCTIONS.md`** to describe your project's conventions, architecture, and rules
4. **Modify `.github/skills/`** to teach the agent patterns specific to your codebase (or remove the existing MCP skill)
5. **Update `copilot-setup-steps.yml`** to install your project's dependencies and run your test suite
6. **Keep the issue and PR templates** — they work for any project

The agent framework (workflows, templates, instructions, skills) is project-agnostic. The specimen codebase is just here to give you a working starting point.

---

## References

- [GitHub Copilot coding agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent)
- [Customizing the development environment](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment)
- [Actions Runner Controller (ARC)](https://docs.github.com/en/actions/concepts/runners/actions-runner-controller)
- [ARC Quickstart](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners-with-actions-runner-controller/quickstart-for-actions-runner-controller)
- [Azure Kubernetes Service (AKS)](https://learn.microsoft.com/en-us/azure/aks/)
