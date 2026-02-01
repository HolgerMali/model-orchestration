"""
PURPOSE: Advanced loop and unproductive state detection using LLM diagnostics.
CONTEXT: Valis Core Engine / Monitoring Layer.
"""
import logging
from typing import List, Dict, Any, Optional
from python_engine.core.llm_client import LLMClient
from python_engine.core.config_manager import get_dynamic_settings

logger = logging.getLogger(__name__)

DIAGNOSTIC_PROMPT = """You are a sophisticated AI diagnostic agent specializing in identifying when a conversational AI is stuck in an unproductive state. Your task is to analyze the provided conversation history and determine if the assistant has ceased to make meaningful progress.

An unproductive state is characterized by one or more of the following patterns over the last 5 or more assistant turns:

1. Repetitive Actions: The assistant repeats the same tool calls or conversational responses a decent number of times. This includes simple loops (e.g., tool_A, tool_A, tool_A) and alternating patterns (e.g., tool_A, tool_B, tool_A, tool_B, ...).

2. Cognitive Loop: The assistant seems unable to determine the next logical step. It might express confusion, repeatedly ask the same questions, or generate responses that don't logically follow from the previous turns, indicating it's stuck and not advancing the task.

Crucially, differentiate between a true unproductive state and legitimate, incremental progress. 
For example, a series of 'tool_A' tool calls that make small, distinct changes to the same file (like adding docstrings to functions one by one) is considered forward progress and is NOT a loop. A loop would be repeatedly replacing the same text with the same content, or cycling between a small set of files with no net change.

CONVERSATION HISTORY:
{history}

RESPONSE FORMAT:
You must respond in JSON format with the following keys:
- "is_stuck": boolean
- "reason": "Short explanation of why it is stuck or why it is still making progress"
- "suggested_fix": "A hint for the assistant to break the loop, or null if not stuck"
"""

class ProgressMonitor:
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()

    def check_for_loop(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Analyzes the conversation history to see if the agent is stuck.
        """
        settings = get_dynamic_settings()
        
        # Format history for the prompt (only last 10 turns to save tokens)
        history_str = ""
        for m in messages[-10:]:
            role = m['role'].upper()
            content = str(m['content'])[:500] # Truncate long tool outputs
            history_str += f"[{role}]: {content}\n---\n"

        prompt = settings.diagnostic_prompt.format(history=history_str)
        
        try:
            # Use a fast model for diagnostics
            response = self.llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model=settings.router_fallback_model,
                interactive=False
            )
            
            from python_engine.core.utils import extract_json
            result = extract_json(response.content)
            
            if result:
                return result
            return {"is_stuck": False, "reason": "Could not parse diagnostic output"}
            
        except Exception as e:
            logger.error(f"Diagnostic check failed: {e}")
            return {"is_stuck": False, "reason": f"Error during check: {e}"}
