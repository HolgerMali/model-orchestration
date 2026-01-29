"""
PURPOSE: Analysis of execution errors and generation of recovery plans.
CONTEXT: Valis Core Engine / Orchestration Layer.
COMPONENTS: RecoveryAgent.
PHASE: Phase 5.1 (Model Management)
"""
import logging
from python_engine.core.llm_client import LLMClient
from python_engine.core.config_manager import get_dynamic_settings

logger = logging.getLogger(__name__)

class RecoveryAgent:
    """
    An agent responsible for diagnosing errors and suggesting actionable recovery steps.
    """
    def __init__(self, llm_client: LLMClient) -> None:
        """
        Initializes the RecoveryAgent with an LLM client.
        """
        self.llm = llm_client

    def recover(self, error: Exception, context: str) -> str:
        """
        Analyzes an exception within a given context and returns a suggested recovery plan.
        
        Args:
            error: The exception that occurred.
            context: The text context (e.g., prompt or activity) where the error happened.
            
        Returns:
            A string describing the recovery plan.
        """
        settings = get_dynamic_settings()
        prompt = settings.recovery_prompt.format(error=str(error), context=context)
        
        try:
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model=settings.default_recovery_model
            )
            logger.info(f"Recovery Plan: {response.content}")
            return response.content
        except Exception as e:
            logger.error(f"Recovery failed: {e}")
            return "Unable to recover."
