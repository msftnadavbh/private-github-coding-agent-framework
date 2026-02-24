# Architecture

This document describes the end-to-end system architecture for the GitHub Coding Agent Framework — how GitHub Copilot coding agent (and partner agents) makes real code changes in your repository using GitHub Actions runners.

---

## The Two-Phase Model

Understanding how the coding agent works requires understanding that there are **two distinct phases** running on the same runner.

### Phase 1: Environment Setup (defined in YAML)

When the coding agent starts a session, it triggers `.github/workflows/copilot-setup-steps.yml`. This is a **normal GitHub Actions workflow** — you define the steps, they run in order, and the job completes. In this framework, the steps are:

1. `actions/checkout@v5` — clone the repository
2. `actions/setup-python@v5` — install Python 3.11
3. `pip install -e ".[dev]"` — install project dependencies and dev tools
4. `pytest tests/ -v` — run baseline tests so the agent sees what passes
5. `ruff check` + `mypy` — run linters so the agent sees pre-existing issues

This phase takes ~1-2 minutes. After it completes, the runner environment has Python, all dependencies, and a baseline test/lint report.

### Phase 2: Autonomous Agent Work (NOT defined in any YAML)

After the setup steps finish, the **Copilot coding agent takes over the same runner**. It gets a Bash shell and works autonomously — there is no workflow file controlling this phase. The agent:

1. **Reads** `.github/COPILOT_INSTRUCTIONS.md` for project-specific rules and constraints
2. **Explores** the codebase — reads files, understands the structure
3. **Plans** its approach based on the task description (issue body or prompt)
4. **Makes changes** — edits source files, creates new files
5. **Runs tests** — `pytest tests/ -v` to verify changes work
6. **Runs linters** — `black`, `ruff`, `mypy` to ensure code quality
7. **Iterates** — if tests fail or linters complain, it fixes and re-runs
8. **Pushes commits** to a new branch
9. **Opens a pull request** using the repo's PR template

This phase typically takes 3-10 minutes depending on task complexity. The Copilot service drives the agent remotely — sending commands to the Bash shell, reading output, deciding the next step. The agent's behavior is shaped by:

- **COPILOT_INSTRUCTIONS.md** — your rules (code style, security, what not to modify)
- **Agent Skills** — specialized instructions in `.github/skills/` that Copilot loads when relevant (e.g., the `add-mcp-tool` skill teaches the 7-file pattern for adding new tools)
- **The task description** — the issue body, prompt, or PR comment that started the session
- **The codebase itself** — the agent reads existing code and mimics its patterns
- **Tool configs** — `pyproject.toml` settings for black, ruff, mypy, pytest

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
         Same runner. Same environment. Two different control planes.
```

> **Key insight:** The setup steps exist so that when Phase 2 begins, the agent doesn't waste time installing Python or dependencies. It can immediately start reading code and making changes. The baseline test/lint run also gives the agent a "known good state" — it knows which tests were already passing before it started.

---

## End-to-End Flow

```mermaid
flowchart LR
    subgraph Human["Developer Machine"]
        IDE["VS Code / IDEA<br/>(or GitHub.com)"]
    end

    subgraph GitHub["GitHub"]
        CopilotService["GitHub Copilot<br/>Service"]
        CodingAgent["Copilot Coding<br/>Agent Session"]
        ActionsService["GitHub Actions<br/>Service"]
        Repo["Your Repository"]
        PR["Pull Request"]
    end

    subgraph Runner["Runner (GitHub-hosted or Self-hosted)"]
        RunnerPod["Ephemeral Runner"]
    end

    IDE -->|"1. Prompt / Issue"| CopilotService
    CopilotService -->|"2. Create session"| CodingAgent
    CodingAgent -->|"3. Trigger Actions job"| ActionsService
    ActionsService -->|"4. Dispatch to runner"| RunnerPod
    RunnerPod -->|"5. Run copilot-setup-steps<br/>+ agent work"| RunnerPod
    RunnerPod -->|"6. Push commits"| Repo
    Repo -->|"7. Open PR"| PR
    PR -->|"8. Request review"| IDE
```

---

## Component Breakdown

### 1. Developer Machine (IDE or GitHub.com)

The human starting point. You can delegate a task to Copilot coding agent from:

- **VS Code**: Open Copilot Chat, type a prompt, click **Delegate to Coding Agent**.
- **JetBrains IDEs** (IntelliJ IDEA, PyCharm, etc.): Open Copilot Chat, type a prompt, click **Delegate to Coding Agent**.
- **GitHub.com**: Assign an issue to Copilot, use the Agents panel, or use Copilot Chat with `/task`.
- **Other entry points**: GitHub CLI (`gh agent-task create`), Raycast, GitHub Mobile.

The IDE is only the trigger — all work happens server-side.

### 2. GitHub Copilot Service

The cloud-based Copilot service receives the prompt and orchestrates the coding agent session. It determines the target repository, selects the model, and starts the autonomous workflow.

### 3. Copilot Coding Agent Session

The coding agent is an autonomous AI agent that:

- Runs inside a GitHub Actions workflow environment.
- Has access to a Bash shell, can read/write files, run commands, and interact with the repository.
- Executes the `copilot-setup-steps` job first (from `.github/workflows/copilot-setup-steps.yml`) to prepare dependencies and tools.
- Then explores the codebase, makes changes, runs tests/linters, and iterates.
- Pushes commits and opens a pull request when done.

Per GitHub docs: *"Copilot has access to its own ephemeral development environment, powered by GitHub Actions, where it can explore your code, make changes, execute automated tests and linters and more."*

#### Partner Agents (Claude, Codex)

In addition to the default Copilot coding agent, GitHub supports **partner coding agents** — currently **Claude** (Anthropic) and **Codex** (OpenAI). These are toggled at the org/account level under **Settings → Copilot → Copilot coding agent → Partner Agents**.

All three agents share the same execution model:

| Agent | How to invoke | AI model runs at |
|---|---|---|
| **Copilot** (default) | Assign issue to `copilot` | GitHub-side (model varies by plan; see [GitHub docs](https://docs.github.com/en/copilot/concepts/agents/coding-agent)) |
| **Claude** | Assign issue to `@claude` or mention in comment | Anthropic |
| **Codex** | Assign issue to `@codex` or mention in comment | OpenAI |

Key point: **all partner agents use the same `copilot-setup-steps.yml`**. The `runs-on` label routes all of them to the same runner. The runner is just the execution sandbox — AI inference happens server-side at each provider.

To enable partner agents: **Settings → Copilot → Copilot coding agent → Allow Claude coding agent / Allow Codex coding agent → On**.

### 4. GitHub Actions Service

GitHub Actions is the execution backbone. When the coding agent starts:

1. It triggers the `copilot-setup-steps` workflow in the target repository.
2. The Actions service dispatches the job to a runner matching the `runs-on` label.
3. By default, this framework uses `ubuntu-latest` (GitHub-hosted). For self-hosted runners, change the label to match your ARC runner scale set.

### 5. Runner Options

#### GitHub-hosted Runners (Default)

The simplest option — no infrastructure to manage. The workflow specifies `runs-on: ubuntu-latest` and GitHub provides an ephemeral runner.

#### Self-hosted Runners with ARC on AKS

For organizations that need private networking, custom images, or cost control, you can use **Actions Runner Controller (ARC)** on **Azure Kubernetes Service (AKS)**:

| Component | Namespace | Role |
|---|---|---|
| **Controller Manager** | `arc-systems` | Watches for `AutoScalingRunnerSet` resources, manages the lifecycle |
| **Runner ScaleSet Listener** | `arc-systems` | Maintains an HTTPS long-poll connection to GitHub Actions Service, listens for `Job Available` messages |
| **Ephemeral Runner Pods** | `arc-runners` | Created on-demand when jobs arrive, destroyed after the job completes |

**How ARC scales:**

1. The Listener receives a `Job Available` message from GitHub Actions Service.
2. The Listener patches the `EphemeralRunnerSet` to increase the replica count.
3. A new runner pod is created in the `arc-runners` namespace.
4. The runner pod registers with GitHub using a Just-in-Time (JIT) token.
5. The runner executes the job (copilot-setup-steps + agent work).
6. After the job completes, the pod is deleted.

To use ARC, change `runs-on` in the workflow to match your Helm release name (e.g., `arc-copilot-agent`).

### 6. Pull Request

The final output. The coding agent:

1. Creates a new branch from the default branch (or specified base branch).
2. Pushes commits with its code changes.
3. Opens a pull request using the repo's PR template.
4. Requests a review from the human who started the task.

---

## Runner Routing

The entire routing from "Copilot starts a session" to "a runner executes the job" depends on **one value matching the runner configuration**:

**In the workflow** (`.github/workflows/copilot-setup-steps.yml`):
```yaml
runs-on: ubuntu-latest  # or your self-hosted runner label
```

For GitHub-hosted runners, `ubuntu-latest` just works. For self-hosted ARC runners, the Helm chart's **installation name** becomes the **runner label**:

```bash
helm install arc-copilot-agent ...
```

GitHub Actions matches `runs-on: "arc-copilot-agent"` to the runner scale set installed with that name.

```
copilot-setup-steps.yml                    Runner
┌──────────────────────────┐              ┌──────────────────────────┐
│ runs-on: "ubuntu-latest" │  ── match ── │ GitHub-hosted runner     │
│   (or your label)        │      ▲       │   (or ARC runner pod)    │
└──────────────────────────┘      │       └──────────────────────────┘
                                  │
                          GitHub Actions
                          routes the job
                          to the runner with
                          this label
```

---

## Network Flow

When using self-hosted runners, you must allow outbound connections to the following destinations:

```mermaid
flowchart TB
    subgraph Runner["Runner (GitHub-hosted or Self-hosted)"]
        RunnerPod["Runner"]
    end

    subgraph Egress["Required Egress Destinations"]
        GH["github.com<br/>api.github.com"]
        Actions["*.actions.githubusercontent.com"]
        Packages["ghcr.io<br/>*.pkg.github.com"]
        Uploads["uploads.github.com<br/>user-images.githubusercontent.com"]
        CopilotAPI["api.business.githubcopilot.com<br/>api.enterprise.githubcopilot.com<br/>api.individual.githubcopilot.com"]
        PyPI["pypi.org<br/>files.pythonhosted.org"]
    end

    RunnerPod --> GH
    RunnerPod --> Actions
    RunnerPod --> Packages
    RunnerPod --> Uploads
    RunnerPod --> CopilotAPI
    RunnerPod --> PyPI
```

### Egress Requirements

| Category | Hosts | Purpose |
|---|---|---|
| **GitHub core** | `github.com`, `api.github.com`, `*.actions.githubusercontent.com`, `codeload.github.com` | Standard GitHub Actions connectivity |
| **GitHub packages** | `ghcr.io`, `*.pkg.github.com` | Container images and packages |
| **Copilot agent uploads** | `uploads.github.com`, `user-images.githubusercontent.com` | File uploads from the agent |
| **Copilot API** | `api.business.githubcopilot.com` (Business), `api.enterprise.githubcopilot.com` (Enterprise), `api.individual.githubcopilot.com` (Pro/Pro+) | Copilot service communication |
| **Python packages** | `pypi.org`, `files.pythonhosted.org` | `pip install` for project dependencies |

> **Important:** The integrated agent firewall is **not compatible** with self-hosted runners. You must disable it in the repository settings: Settings → Copilot → Coding agent → Enable firewall → **Off**. Instead, control network access at the Kubernetes/Azure networking level (NSGs, Azure Firewall, network policies).

See the [full list of required domains for self-hosted runners](https://docs.github.com/en/actions/reference/runners/self-hosted-runners#accessible-domains-by-function).

---

## What Happens When You Assign a Task

```mermaid
sequenceDiagram
    participant H as Human
    participant GH as GitHub.com
    participant CA as Coding Agent
    participant AS as Actions Service
    participant R as Runner

    Note over H,R: TRIGGER
    H->>GH: Assign issue to Copilot / Delegate from IDE
    GH->>CA: Create agent session

    Note over CA,R: PHASE 1 — ENVIRONMENT SETUP (copilot-setup-steps.yml)
    CA->>AS: Trigger copilot-setup-steps workflow
    AS->>R: Dispatch job to matching runner
    R->>R: checkout repo, install Python 3.11
    R->>R: pip install -e ".[dev]"
    R->>R: pytest (baseline), ruff + mypy (baseline)

    Note over CA,R: PHASE 2 — AUTONOMOUS AGENT WORK (no YAML)
    CA->>R: Agent takes over Bash shell
    R->>R: Read COPILOT_INSTRUCTIONS.md
    R->>R: Explore codebase, plan approach
    R->>R: Edit files, create tests
    R->>R: Run pytest, fix failures, iterate
    R->>R: Run black, ruff, mypy, fix issues
    R->>GH: Push commits to new branch
    R->>GH: Open pull request
    GH->>H: Request review notification

    Note over R: Runner destroyed (ephemeral)
```

---

## References

- [About GitHub Copilot coding agent](https://docs.github.com/en/copilot/concepts/agents/coding-agent)
- [Customizing the development environment for Copilot coding agent](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment)
- [Actions Runner Controller](https://docs.github.com/en/actions/concepts/runners/actions-runner-controller)
- [Customizing or disabling the firewall for Copilot coding agent](https://docs.github.com/en/copilot/customizing-copilot/customizing-or-disabling-the-firewall-for-copilot-coding-agent)
- [Self-hosted runners reference](https://docs.github.com/en/actions/reference/runners/self-hosted-runners)
- [Azure Kubernetes Service (AKS) documentation](https://learn.microsoft.com/en-us/azure/aks/)
