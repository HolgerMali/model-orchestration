# Valis Python Engine

The intelligent core for model orchestration and LLM lifecycle management.

## Overview

**Valis Python Engine** is a high-performance, modular orchestrator designed to manage LLM interactions, model configurations, and complex reasoning loops. It serves as the backend engine for the Valis ecosystem, providing robust routing, self-healing fallbacks, and comprehensive telemetry.

> [!NOTE]
> **Local First Philosophy**: All data (models, telemetry, settings) is stored locally in the `./data/` and `./workspace/` directories to ensure privacy and transparency.

## Key Features

- **🧠 Lead System Architect**: Advanced planning mode that decomposes complex requests into a `plan.json` containing specific, contextualized worker prompts.
- **🛡️ Controller/Worker Isolation**: Strict separation of concerns. Workers execute tasks in isolated loops and are forbidden from modifying system files (e.g., `todo/`).
- **🩹 API Resilience**: Automatic retries with exponential backoff for transient LLM API errors (404, 429, 5xx) ensure stable long-running jobs.
- **🧩 Flexible Tool Parsing**: Advanced State-Machine parser supports multiple JSON dialects from various LLM providers (Standard & Key-based formats).
- **🔍 Intelligent Loop Detection**: Uses an LLM-based **Progress Monitor** to detect cognitive loops and unproductive states, providing actionable advice to the worker.
- **🔄 Dynamic Re-Planning**: Automated recovery flow where the Architect updates the remaining plan if a worker fails permanently.
- **🖥️ Live GUI Monitoring**: Optional Tkinter-based log windows (`OpenLogWindows=true`) with color-coded tags for Orchestrator and individual Workers.
- **⚡ Hybrid Routing Engine**: Ultra-fast intent detection using heuristics (**Fast Path**) and LLM-based routing (**Smart Path**).
- **📁 Isolated Workspaces**: Dedicated sandboxes for every session including `todo/`, `output/`, and `logs/`.
- **🔄 Persistence & Resuming**: Pause and continue complex tasks at any time using the `--session` flag.
- **📊 Real-time Monitoring**: Track PIDs, heartbeats, and job status via the integrated `jobs` manager.

---

## 🛠️ Integrated Agent Tools

Protected by **Security Guardrails** in `core/config.py`.

### 📂 File System & Exploration
- **`file_write`**: Saves content to the workspace. Includes automatic backups (`.bak`) and path-traversal protection.
- **`file_read`**: Reads workspace files securely.
- **`list_directory`**: Explores the workspace structure.
- **`file_search`**: Regex-based search within allowed paths.

### 🌐 Information & Discovery
- **`web_scrape`**: Extracts text from URLs using BeautifulSoup4. Features a wildcard-enabled domain allow/blocklist.
- **`model_search`**: Allows agents to query `models.db` for the best available model based on cost and reasoning quality.

### 💻 Execution & Logic
- **`shell_command`**: Executes commands from a strict allowlist (`ls`, `git`, `grep`, etc.).
- **`python_repl`**: A stateful Python interpreter with an **AST-based Soft Sandbox** to block dangerous operations.

---

## 🏗️ Architecture & Workflow

```mermaid
graph TD
    A[User Input] --> B{Hybrid Router}
    B -- "Fast Path" --> C[Simple Chat]
    B -- "Smart Path" --> D{Session exists?}
    D -- No --> F[Architect: Create plan.json]
    D -- Yes --> E[Load existing plan.json]
    F --> G[Controller: Loop through Steps]
    E --> G
    G --> H[Spawn Isolated Worker]
    H --> I{Progress Monitor}
    I -- "Unproductive" --> J[Inject Advice]
    J --> H
    H -- "SUCCESS" --> K[Controller: Update plan.md/json]
    H -- "PERMANENT FAIL" --> L[Architect: Re-Planning]
    L --> G
    K -- "Next Task" --> G
    G -- "All Done" --> M[Final Result]
```

---

## 📂 Data & Workspace Structure

- **`data/models.db`**: AI-evaluated model intelligence.
- **`data/jobs.db`**: Process tracking (PID, Status, Heartbeat).
- **`workspace/{session_id}/`**:
    - `todo/plan.json`: The **Source of Truth** containing detailed worker instructions.
    - `todo/plan.md`: Human-readable progress view.
    - `output/`: All generated artifacts.
    - `logs/session.log`: Detailed interaction trace including model names and debug info.

---

## 🛡️ Privacy / Datenschutz (GDPR)

The Valis Python Engine is designed with a **Privacy-First** approach. All operational data is stored locally on your machine.

### Data Locations
- **Operational Data**: `./data/` (Databases) and `./workspace/` (Session files).
- **Session State**: `./.python_engine_state/` (Persistence across restarts).
- **User Config**: `~/.python_engine/` (Global settings and overlays).
- **Credentials**: `.env` (Your API keys).

### How to Delete Your Data
To exercise your right to be forgotten or simply reset the engine:
1. **Remove Session Data**: Delete the `workspace/` and `.python_engine_state/` directories.
2. **Remove Analytics**: Delete the `data/telemetry.db` file.
3. **Full Reset**: Delete the `data/`, `workspace/`, `.python_engine_state/`, and `~/.python_engine/` directories.

*No data is transmitted to external servers except for your prompts to the LLM providers (e.g., OpenRouter) as configured.*

---

## 🚀 Getting Started

### Installation
```bash
pip install -r requirements.txt
```

### Essential Commands
```bash
# Start a new task
python main.py run "Create a recipe website"

# List and monitor jobs
python main.py jobs list --active

# Resume a session
python main.py run --session <session_id>

# Identify and fix crashed processes
python main.py jobs cleanup
```

---

## 🗺️ Roadmap

- [x] **Phase 6.1**: Task Manager, Persistence & Robust JSON Parsing.
- [ ] **Phase 6.2**: Multi-Worker Parallelization.
- [ ] **Phase 7**: WebSocket & SSE Integration for Frontend.

---
*Part of the Valis Personal OS ecosystem.*
