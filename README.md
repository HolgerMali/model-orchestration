# Valis Python Engine

The intelligent core for model orchestration and LLM lifecycle management.

## Overview

**Valis Python Engine** is a high-performance, modular orchestrator designed to manage LLM interactions, model configurations, and complex reasoning loops. It serves as the backend engine for the Valis ecosystem, providing robust routing, self-healing fallbacks, and comprehensive telemetry.

> [!NOTE]
> **Local First Philosophy**: All data (models, telemetry, settings) is stored locally in the `./data/` directory to ensure privacy and transparency.

## Key Features

- **🧠 Intelligent Model Discovery**: Automatic synchronization with providers like OpenRouter, featuring **AI-driven Quality Scoring**.
- **⚡ Hybrid Routing Engine**: Ultra-fast intent detection using a combination of heuristics (**Fast Path**) and LLM-based routing (**Smart Path**).
- **🛡️ Self-Healing Resilience**: Automated fallback chains to handle 429 (Rate Limit) errors and provider outages without user interruption.
- **💰 Zero-Cost Strategy**: Built-in intelligent filters to prioritize high-performance free models.
- **🛠️ Interactive Setup**: A guided CLI wizard with **[RECOMMENDED]** markers to help configure optimal model roles.
- **📊 Deep Telemetry**: Granular tracking of tokens, latency, and routing efficiency.

---

## 💎 The "Judge" System (Model Intelligence)

The engine's primary differentiator is its ability to evaluate models beyond simple technical specs.

### Grounded Evaluation
We don't just trust provider descriptions. The engine performs **Grounded Evaluation**:
1.  **Raw Data Injection**: Technical JSON metadata is ingested.
2.  **Judge-LLM Analysis**: A specialized "Judge" (e.g., **Gemma 3**) analyzes the data.
3.  **Qualitative Scoring**: Translates raw specs into actionable scores for **Reasoning 🧠** and **Tool-Use 🛠️**. View these rankings directly in the CLI with intuitive icons: Reasoning 🧠, Tool-Use 🛠️, and Star Ratings ⭐.

### Efficient Delta-Sync
To minimize API overhead, the system uses **MD5-based Delta-Sync**. It only triggers a re-evaluation if the model's technical signature has changed, ensuring the local intelligence database is always up-to-date but never wasteful.

---

## 🛡️ Resilience Layer (Self-Healing)

The engine is built to survive the "chaos" of free-tier and unstable providers.

- **Automatic Fallback Chains**: If a model returns a 429 (Rate Limit) or 500 error, the system immediately switches to a pre-configured fallback model.
- **Fail-Fast Logic**: We prioritize user experience. If a primary model is struggling, the system "fails forward" to the next best available option in milliseconds.

---

## 🚦 Hybrid Router (Performance)

We distinguish between simple tasks and complex reasoning to optimize for both speed and cost.

1.  **Fast Path (< 1ms)**: Hard-coded heuristics and regex-based intent detection for common queries.
2.  **Smart Path (LLM Router)**: For ambiguous tasks, a low-latency LLM decides whether a simple chat model or a heavy-duty Agent is required.

---

## 🏗️ Architecture & Workflow

```mermaid
graph TD
    A[User Input] --> B{Hybrid Router}
    B -- "Fast Path (Heuristics)" --> C[Simple Chat]
    B -- "Smart Path (LLM)" --> D{Complexity Check}
    D -- Simple --> C
    D -- Complex --> E[Agent Loop]
    C --> F[Output]
    E --> F
    F -- "Error / 429" --> G[Resilience Layer]
    G --> H[Fallback Model]
    H --> F
```

---

## 📂 Data Storage

The engine stores all its internal state locally within the project directory:
- **Location**: `./data/` (Automatically created)
- **Model Intelligence**: `./data/models.db` (Evaluations and metadata)
- **Performance Logs**: `./data/telemetry.db` (Token usage and latency)
- **Recovery State**: `./data/recovery_state/` (Resilience tracking)

> [!IMPORTANT]
> The `./data/` directory is listed in `.gitignore` to protect your environment configuration and usage history.

---

## 🚀 Getting Started

### Installation
1.  Clone the repository.
2.  Install dependencies: `pip install -r requirements.txt` (Ensure `questionary`, `pydantic`, `requests` are present).

### The First Run
Initialize your local intelligence database:
```bash
python main.py models sync
```

### Interactive Configuration
Configure your model roles using the wizard:
```bash
python main.py setup
```
*Look for the **[RECOMMENDED]** markers to find the best-performing models for each role.*

---

## 📖 CLI Reference

-   **`setup`**: Interactive configuration wizard.
-   **`models`**:
    -   `sync`: Update model database and evaluations.
    -   `list`: View models with AI-ratings.
    -   `inspect <id>`: Detailed technical & qualitative specs.
-   **`run`**: Execute the orchestration pipeline.

### 🪄 The "Magic" Moment (Examples)

Try these commands to see the engine in action:

```bash
# Run a simple query (Fast Path / Heuristics)
python main.py run "What is 2+2?"

# Run a complex task (Smart Path / Agent Loop)
python main.py run "Search for Python files and list their imports"
```

-   **`optimize`**: Tune heuristics and routing logic.

---

## ⚠️ Known Behavior & Limitations

-   **Agent Steps**: Agent loops are currently capped at **5 steps** to prevent infinite recursion or excessive cost with smaller models.
-   **Provider Latency**: While our internal routing is < 1ms, total response time depends on the upstream provider.

---

## 🗺️ Roadmap

-   **Phase 6**: Implementation of Task Manager & Background Workers.
-   **Cross-Platform**: Expansion of telemetry dashboards.

---
*Part of the Valis Personal OS ecosystem.*
