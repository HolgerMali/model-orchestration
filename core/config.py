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
        default_factory=lambda: os.getenv("MODEL_FREE", "true").lower() == "true"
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
        
        return issues
    
    def __post_init__(self) -> None:
        """Validate configuration and ensure data directories exist after initialization."""
        # Ensure data directories exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.recovery_state_path.mkdir(parents=True, exist_ok=True)
        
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
