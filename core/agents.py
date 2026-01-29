"""
PURPOSE: Implementation of execution agents (SimpleRunner and AgentLoop).
CONTEXT: Valis Core Engine / Agent Execution Layer.
COMPONENTS: SimpleRunner, AgentLoop.
PHASE: Phase 5.1 (Model Management)
"""
import logging
import json
from typing import List, Any
from python_engine.core.types import LLMResponse, StepData
from python_engine.core.llm_client import LLMClient
from python_engine.tools.base import AgentTool

from python_engine.core.config_manager import get_dynamic_settings

logger = logging.getLogger(__name__)

class SimpleRunner:
    """
    A lightweight runner for single-turn chat completion tasks.
    """
    def __init__(self, llm_client: LLMClient):
        """Initializes the SimpleRunner with an LLM client."""
        self.llm = llm_client

    def run(self, prompt: str) -> str:
        """
        Processes a single prompt and returns the LLM's response content.
        
        Args:
            prompt: The user input to process.
            
        Returns:
            The raw text response from the LLM.
        """
        settings = get_dynamic_settings()
        logger.info(f"SimpleRunner processing prompt: {prompt}")
        
        response = self.llm.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model=settings.default_chat_model
        )
        return response.content

class AgentLoop:
    """
    A multi-step agent loop with tool-calling capabilities.
    """
    def __init__(self, llm_client: LLMClient, tools: List[AgentTool]):
        """
        Initializes the AgentLoop with an LLM client and a list of available tools.
        """
        self.llm = llm_client
        self.tools = {t.name: t for t in tools}
        self.tool_definitions = [t.get_definition() for t in tools]

    def run(self, prompt: str, max_steps: int = 5) -> str:
        """
        Executes a multi-turn reasoning and acting loop.
        
        Args:
            prompt: The user input or task description.
            max_steps: Maximum number of reasoning steps/iterations.
            
        Returns:
            The final result of the agent's execution or a termination message.
        """
        settings = get_dynamic_settings()
        messages = [
            {"role": "system", "content": f"You are a helpful agent. You have access to these tools: {json.dumps(self.tool_definitions)}. Use them if needed. If you use a tool, output JSON with 'tool_name' and 'parameters'. If done, output 'FINAL: <answer>'."},
            {"role": "user", "content": prompt}
        ]
        
        for step in range(max_steps):
            logger.info(f"Agent Step {step+1}")
            response = self.llm.chat_completion(messages, model=settings.default_agent_model)
            content = response.content
            logger.info(f"Agent: {content}")
            
            messages.append({"role": "assistant", "content": content})
            
            if "FINAL:" in content:
                return content.split("FINAL:", 1)[1].strip()
            
            # Simple heuristic for tool usage in this mock loop
            # Real implementation would use function calling API or stricter parsing
            if "{" in content and "}" in content:
                try:
                    # Extract JSON
                    start = content.find("{")
                    end = content.rfind("}") + 1
                    json_str = content[start:end]
                    data = json.loads(json_str)
                    
                    tool_name = data.get("tool_name")
                    params = data.get("parameters", {})
                    
                    if tool_name in self.tools:
                        logger.info(f"Executing tool: {tool_name}")
                        result = self.tools[tool_name].execute(**params)
                        messages.append({"role": "user", "content": f"Tool Output: {result}"})
                    else:
                        messages.append({"role": "user", "content": f"Error: Tool '{tool_name}' not found."})
                except json.JSONDecodeError:
                     messages.append({"role": "user", "content": "Error: Invalid JSON for tool call."})
            else:
                 # If no tool and no FINAL, just continue or ask for clarification? 
                 # For now, let's assume it's just chatting.
                 pass

        return "Max steps reached."
