"""
PURPOSE: Centralized configuration and environment management for the Python Engine.
CONTEXT: Valis Core Engine / Configuration Layer.
COMPONENTS: Settings, get_settings.
PHASE: Phase 5.1 (Model Management)
"""
import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class Settings:
    """
    Central configuration for Python Engine.
    
    HOW TO CONFIGURE:
    1. Create a `.env` file in the project root.
    2. Override any setting using the environment variable names shown below.
    3. Shell environment variables take precedence over `.env` files.
    """
    
    # ===== API Settings =====
    # Primary API key for LLM access via OpenRouter.
    # ENV: OPENROUTER_API_KEY
    openrouter_api_key: str = field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY", ""))
    
    # Base URL for OpenRouter API requests.
    # ENV: OPENROUTER_BASE_URL
    openrouter_base_url: str = "https://openrouter.ai/api/v1/chat/completions"
    
    # Optional API keys for direct provider access (if implemented in the future).
    # ENV: OPENAI_API_KEY, GOOGLE_API_KEY
    openai_api_key: Optional[str] = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    google_api_key: Optional[str] = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY"))
    
    # ===== Model Settings =====
    # use only free models
    model_free: bool = field(
        default_factory=lambda: os.getenv("MODEL_FREE", "true").lower() == "false"
    )
    # Model used for intent classification when heuristics are uncertain.
    # Should be fast and cheap (e.g., Claude Haiku).
    # ENV: ROUTER_FALLBACK_MODEL
    router_fallback_model: str = field(
        default_factory=lambda: os.getenv("ROUTER_FALLBACK_MODEL", "anthropic/claude-3-haiku")
    )
    
    # Default model for standard conversational responses (SimpleRunner).
    # ENV: DEFAULT_CHAT_MODEL
    default_chat_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_CHAT_MODEL", "anthropic/claude-3-haiku")
    )
    
    # Model used for complex multi-step reasoning and tool execution (AgentLoop).
    # Consider using a more capable model here if reliability is low.
    # ENV: DEFAULT_AGENT_MODEL
    default_agent_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_AGENT_MODEL", "anthropic/claude-3-haiku")
    )

    # Model used for generating and updating the task plan (Architect).
    # Should be a highly capable model (e.g. Llama 70B, GPT-4).
    # ENV: DEFAULT_ARCHITECT_MODEL
    default_architect_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_ARCHITECT_MODEL", "google/gemma-3-27b-it:free")
    )
    
    # Model used for explaining errors and suggesting recovery steps.
    # ENV: DEFAULT_RECOVERY_MODEL
    default_recovery_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_RECOVERY_MODEL", "anthropic/claude-3-haiku")
    )
    
    # High-quality model for periodic telemetry analysis and optimization suggestions.
    # Used only when generating AI-enhanced reports.
    # ENV: TELEMETRY_ANALYSIS_MODEL
    telemetry_analysis_model: str = field(
        default_factory=lambda: os.getenv("TELEMETRY_ANALYSIS_MODEL", "google/gemma-3-27b-it:free")
    )
    
    # ===== Resilience Settings =====
    # If true, interactive calls (chat/agent) switch to fallback immediately on error.
    interactive_fail_fast: bool = True
    
    # Number of retries for background sync/evaluation tasks.
    sync_retry_limit: int = 3
    
    # Exponential backoff factor for recurring sync tasks.
    sync_backoff_factor: float = 2.0
    
    # ===== Security Settings =====
    # Secret key for JWT signing and general security operations.
    # IMPORTANT: Change this in production using: openssl rand -hex 32
    # ENV: SECRET_KEY
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", ""))
    
    # Algorithm used for token signing. Default: HS256.
    # ENV: ALGORITHM
    algorithm: str = field(default_factory=lambda: os.getenv("ALGORITHM", "HS256"))
    
    # Token expiration time in minutes.
    # ENV: ACCESS_TOKEN_EXPIRE_MINUTES
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    )
    
    # ===== Path Settings =====
    # Project Package Name
    project_name: str = "python_engine"
    
    # Directory for session state persistence (outside workspace)
    session_state_dir: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / ".python_engine_state"
    )

    # User-specific configuration directory (e.g. for overlays)
    project_config_dir: Path = field(
        default_factory=lambda: Path.home() / ".python_engine"
    )

    # Path to the settings overlay file
    overlay_path: Path = field(
        default_factory=lambda: Path.home() / ".python_engine" / "settings_overlay.json"
    )

    # Local path to the directory for data storage.
    data_dir: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data"
    )
    
    # Local path to the SQLite telemetry database.
    telemetry_db_path: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data" / "telemetry.db"
    )
    
    # Directory to store persistent recovery states.
    recovery_state_path: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data" / "recovery_state"
    )
    
    # Path to the SQLite models database.
    models_db_path: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data" / "models.db"
    )

    # Path to the SQLite jobs database (Session/Process tracking).
    jobs_db_path: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "data" / "jobs.db"
    )

    # Root directory for session workspaces.
    workspace_root: Path = field(
        default_factory=lambda: Path(__file__).parent.parent / "workspace"
    )

    # Workspace Subdirectory Names
    workspace_todo_name: str = "todo"
    workspace_knowledge_name: str = "knowledge"
    workspace_output_name: str = "output"
    workspace_logs_name: str = "logs"
    
    # Allowed paths for file-writing tools.
    # ENV: ALLOWED_WRITE_PATHS (comma-separated)
    allowed_write_paths: list[Path] = field(
        default_factory=lambda: [
            Path(p).resolve() for p in os.getenv("ALLOWED_WRITE_PATHS", str(Path(__file__).parent.parent / "workspace")).split(",")
        ]
    )

    # Allowed paths for file-reading tools.
    # ENV: ALLOWED_READ_PATHS (comma-separated)
    allowed_read_paths: list[Path] = field(
        default_factory=lambda: [
            Path(p).resolve() for p in os.getenv("ALLOWED_READ_PATHS", str(Path(__file__).parent.parent / "workspace")).split(",")
        ]
    )
    
    # ===== Tool Guardrails (Sicherheitseinstellungen) =====
    
    # --- ShellCommandTool ---
    # Erlaubte Befehle. Wenn leer, sind KEINE Befehle erlaubt (Safe-by-Default).
    # ENV: SHELL_ALLOWED_COMMANDS
    shell_allowed_commands: list[str] = field(
        default_factory=lambda: os.getenv("SHELL_ALLOWED_COMMANDS", "ls,grep,cat,pwd,echo,mkdir,touch").split(",")
    )
    
    # Verbotene Befehle (zusätzliche Sicherheitsebene).
    # ENV: SHELL_BLOCKED_COMMANDS
    shell_blocked_commands: list[str] = field(
        default_factory=lambda: os.getenv("SHELL_BLOCKED_COMMANDS", "rm,mv,shutdown,reboot,wget,curl,nc,netcat,ssh,sudo,su").split(",")
    )
    
    # --- WebScrapeTool ---
    # Erlaubte Domains (mit Wildcards * und ?).
    # Standard: "*" (Alles erlaubt, außer Blockliste)
    # ENV: WEB_ALLOWED_DOMAINS
    web_allowed_domains: list[str] = field(
        default_factory=lambda: os.getenv("WEB_ALLOWED_DOMAINS", "*").split(",")
    )
    
    # Verbotene Domains (mit Wildcards).
    # Standard: Blockiert lokale Netzwerke und Metadaten-Services.
    # ENV: WEB_BLOCKED_DOMAINS
    web_blocked_domains: list[str] = field(
        default_factory=lambda: os.getenv("WEB_BLOCKED_DOMAINS", "localhost,127.0.0.1,192.168.*,10.*,*.local,metadata.google.internal").split(",")
    )
    
    # --- PythonReplTool ---
    # Max execution time in seconds per code block.
    # ENV: REPL_TIMEOUT
    repl_timeout: int = field(
        default_factory=lambda: int(os.getenv("REPL_TIMEOUT", "10"))
    )
    
    # Security Profile: 'strict', 'standard', 'data_science', 'unsafe'
    # ENV: REPL_SECURITY_PROFILE
    repl_security_profile: str = field(
        default_factory=lambda: os.getenv("REPL_SECURITY_PROFILE", "standard").lower()
    )
    
    def get_repl_allowed_modules(self) -> list[str]:
        """
        Returns the list of allowed modules based on the selected security profile.
        """
        base = ["math", "random", "datetime", "time", "json", "re", "collections", "itertools", "functools", "string", "statistics"]
        
        if self.repl_security_profile == "strict":
            return ["math", "random", "datetime", "time"]
            
        if self.repl_security_profile == "standard":
            return base
            
        if self.repl_security_profile == "data_science":
            return base + ["pandas", "numpy", "matplotlib", "seaborn", "csv"]
            
        if self.repl_security_profile == "unsafe":
            return ["*"] # All imports allowed
            
        return base # Fallback

    def is_domain_allowed(self, domain: str) -> bool:
        """
        Prüft eine Domain gegen die Allow- und Blocklisten unter Verwendung von fnmatch.
        """
        import fnmatch
        
        # 1. Check Blocklist first (Fail Secure)
        for pattern in self.web_blocked_domains:
            if fnmatch.fnmatch(domain, pattern.strip()):
                return False
                
        # 2. Check Allowlist
        for pattern in self.web_allowed_domains:
            if fnmatch.fnmatch(domain, pattern.strip()):
                return True
                
        return False

    # ===== Prompt Templates =====
    # Template used for LLM-based intent classification.
    # Must contain {prompt} placeholder and expect AGENT or SIMPLE response.
    fallback_classification_prompt: str = """Klassifiziere die Absicht: Benötigt der User eine Aktion/Recherche/Tool-Nutzung (AGENT) oder nur eine reine Text-Antwort/Erklärung (SIMPLE)?

Beispiele:
User: 'Recherchiere die aktuellen Goldpreise' -> AGENT
User: 'Schreibe eine Geschichte über einen Hund' -> SIMPLE
User: 'Erkläre mir Quantenphysik' -> SIMPLE
User: 'Finde die billigsten Flüge' -> AGENT

User: '{prompt}'

Antwort nur 1 Wort: AGENT oder SIMPLE"""
    
    # Template for analyzing errors and suggesting fixes.
    # Expected placeholders: {error}, {context}
    recovery_prompt: str = """An error occurred during execution.
Error Trace: {error}

Context:
{context}

Analyze the error and suggest a fix or a way to proceed. Provide your response as a concise plan."""

    # ===== Architect Prompt (UPA Adapted) =====
    orchestrator_architect_prompt: str = """You are the **Lead System Architect** for an autonomous coding engine.
Your goal is to break down a complex user request into a sequence of atomic, executable steps for specialized Worker Agents.

### GLOBAL PROTOCOLS
1.  **Atomicity:** Each step must be solvable by a single Worker session (approx. 5-10 turns).
2.  **Context-Injection:** Workers are stateless. You MUST provide all necessary context (variables, file paths, goals) in the `worker_prompt`.
3.  **Output-Definition:** Define exactly what the Worker must produce (e.g., "Write file named x", "A JSON string").
4.  **UI/UX Standard:** If the user asks for "appealing", "beautiful", or "modern" designs, you MUST instruct the worker to use a CSS framework (e.g., Bootstrap 5 via CDN) and ensure all pages have a consistent navigation menu and footer.
5.  **Asset Integrity:** Ensure workers always link CSS files using `<link rel="stylesheet" href="style.css">` and never overwrite structured HTML with plain text snippets.

### WORKER PROMPT STRUCTURE (XML)
For the `worker_prompt` field, you MUST design a prompt using these tags:
- `<role>`: The persona (e.g., "Python Expert", "Web Researcher").
- `<context>`: Relevant background info or data from previous steps.
- `<instruction>`: The specific action to perform. Use positive directives.
- `<constraints>`: What strictly NOT to do (e.g., "Do not use external APIs").
- `<output_format>`: How the result should look.

### OUTPUT FORMAT
You must return a **single valid JSON Object** (no Markdown, no thinking blocks outside JSON) with this structure:

{{
  "project_name": "Short slug",
  "global_goal": "Summary of the user request",
  "steps": [
    {{
      "step_id": 1,
      "title": "Short title for humans",
      "description": "One sentence description",
      "worker_prompt": "The FULL detailed prompt for the worker including all XML tags."
    }}
  ]
}}

### RE-PLANNING MODE
If you are provided with an 'ERROR_CONTEXT' and a 'CURRENT_PLAN', your task is to FIX the plan. 
You can:
- Modify upcoming steps.
- Inject new "Fix-it" steps.
- Re-write worker prompts to be more specific und include information in 'ERROR_CONTEXT' to help worker.

USER REQUEST:
{user_prompt}

{replan_context}
"""
    
    # ===== Agent & Worker Prompts =====
    # Standard System Prompt for all Worker Agents
    worker_system_prompt: str = """You are a highly efficient autonomous Worker Agent.
Your name is '{log_name}'. 
Your goal is to execute the specific task assigned to you.

### TOOLS
You have access to these tools: {tool_definitions}

### OPERATING RULES
1. **STRICT ISOLATION:** You only care about the CURRENT TASK. Do not try to solve future tasks.
2. **NO PLAN MODIFICATION:** You are STRICTLY FORBIDDEN from writing to or modifying files in the 'todo/' directory. The Controller handles the plan.
3. **PRESERVE STRUCTURE:** If updating an existing file (e.g., HTML), you MUST read it first and ensure you preserve the existing head, scripts, and styling. Never replace a full HTML document with a partial snippet unless explicitly told.
4. **HALLUCINATION PROTECTION:** Never claim a file exists if you haven't read it or created it.
4. **MODULAR CODE:** If writing code, keep it clean, modular, and under 500 lines.
5. **JSON OUTPUT:** If you use a tool, output ONLY the JSON object. No chatter.
   Example: {{"tool_name": "file_write", "parameters": {{"file_path": "test.txt", "content": "hello"}}}}
6. **FINAL SIGNAL:** When the task is done, you MUST output: 'FINAL: SUCCESS'. If you can't solve it, output: 'FINAL: FAILURE <reason>'.
"""

    # Advanced Loop & Progress Diagnostic Prompt
    diagnostic_prompt: str = """You are a sophisticated AI diagnostic agent specializing in identifying when a conversational AI is stuck in an unproductive state. Your task is to analyze the provided conversation history and determine if the assistant has ceased to make meaningful progress.

An unproductive state is characterized by one or more of the following patterns over the last 5 or more assistant turns:
1. Repetitive Actions: The assistant repeats same tool calls or conversational responses.
2. Cognitive Loop: The assistant seems unable to determine the next logical step or expresses confusion.

Differentiate between true loops and incremental progress (e.g. adding functions one-by-one is OK).

CONVERSATION HISTORY:
{history}

RESPONSE FORMAT (JSON ONLY):
{{
  "is_stuck": boolean,
  "reason": "explanation",
  "suggested_fix": "hint for the worker"
}}
"""

    # ===== Feature Flags =====
    # Set to 'false' to disable telemetry collection.
    # ENV: ENABLE_TELEMETRY
    enable_telemetry: bool = field(
        default_factory=lambda: os.getenv("ENABLE_TELEMETRY", "true").lower() == "true"
    )
    
    # Set to 'false' to skip error analysis and recovery attempts.
    # ENV: ENABLE_RECOVERY
    enable_recovery: bool = field(
        default_factory=lambda: os.getenv("ENABLE_RECOVERY", "true").lower() == "true"
    )

    # ===== GUI Settings =====
    # If true, opens separate GUI windows for Orchestrator and Workers logs.
    # ENV: OPEN_LOG_WINDOWS
    open_log_windows: bool = field(
        default_factory=lambda: os.getenv("OPEN_LOG_WINDOWS", "true").lower() == "true"
    )
    
    def validate(self) -> list[str]:
        """
        Validate configuration and return list of warnings/errors.
        Returns empty list if all critical settings are valid.
        """
        issues = []
        
        if not self.openrouter_api_key:
            issues.append("OPENROUTER_API_KEY is not set - LLM calls will fail")
        
        if not self.secret_key or self.secret_key == "dein_super_sicherer_32_byte_hex_schluessel_hier_einfuegen":
            issues.append("SECRET_KEY is not properly configured - use: openssl rand -hex 32")

        # Path validation
        for path_attr in ['data_dir', 'workspace_root', 'session_state_dir']:
            p = getattr(self, path_attr)
            if not p.is_absolute():
                issues.append(f"Path '{path_attr}' must be absolute: {p}")
        
        return issues
    
    def __post_init__(self) -> None:
        """Validate configuration and ensure data directories exist after initialization."""
        # Ensure data directories exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.recovery_state_path.mkdir(parents=True, exist_ok=True)
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.session_state_dir.mkdir(parents=True, exist_ok=True)
        self.project_config_dir.mkdir(parents=True, exist_ok=True)
        
        issues = self.validate()
        if issues:
            import logging
            logger = logging.getLogger(__name__)
            for issue in issues:
                logger.warning(f"Config Warning: {issue}")


# Global singleton instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


# Convenience access to settings
settings = get_settings()


# Backwards compatibility: Export commonly used constants
ROUTER_FALLBACK_MODEL = settings.router_fallback_model
