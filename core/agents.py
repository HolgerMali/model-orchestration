"""
PURPOSE: Implementation of execution agents (SimpleRunner and AgentLoop).
CONTEXT: Valis Core Engine / Agent Execution Layer.
COMPONENTS: SimpleRunner, AgentLoop.
PHASE: Phase 5.1 (Model Management)
"""
import logging
import json
from datetime import datetime
from typing import List, Any
from python_engine.core.types import LLMResponse, StepData
from python_engine.core.llm_client import LLMClient
from python_engine.tools.base import AgentTool

from python_engine.core.config_manager import get_dynamic_settings
from python_engine.core.utils import extract_json, extract_all_json
from python_engine.core.gui import gui_manager

logger = logging.getLogger(__name__)

class SimpleRunner:
    """
    A lightweight runner for single-turn chat completion tasks.
    """
    def __init__(self, llm_client: LLMClient, workspace=None):
        """Initializes the SimpleRunner with an LLM client and optional workspace."""
        self.llm = llm_client
        self.workspace = workspace
        self.log_file = self.workspace.logs_dir / "session.log" if self.workspace else None

    def _log_to_session(self, message: str, log_type: str = "INFO"):
        """Writes a message to the session-specific log file and GUI."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_msg = f"[{timestamp}] {message}"
        
        # Auto-detect tag
        tag = log_type
        if "PROMPT" in message:
            tag = "PROMPT"
        elif "RESPONSE" in message:
            tag = "RESPONSE"
        elif "MODEL:" in message:
            tag = "MODEL"

        # File Log
        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(f"{full_msg}\n---\n")
        
        # GUI Log
        gui_manager.log("Orchestrator", message, tag)
        if tag in ["PROMPT", "RESPONSE"]:
            gui_manager.separator("Orchestrator")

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
        
        # Log outgoing prompt
        self._log_to_session(f"SIMPLE RUNNER PROMPT:\n{prompt}", "PROMPT")
        
        response = self.llm.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model=settings.default_chat_model
        )
        
        model_name = response.metadata.get("model", settings.default_chat_model)
        self._log_to_session(f"MODEL: {model_name}", "MODEL")

        # Log response
        self._log_to_session(f"SIMPLE RUNNER RESPONSE:\n{response.content}", "RESPONSE")
        
        return response.content

class AgentLoop:
    """
    A multi-step agent loop with tool-calling capabilities and session logging.
    """
    def __init__(self, llm_client: LLMClient, tools: List[AgentTool], workspace=None, log_name: str = "Agent"):
        """
        Initializes the AgentLoop.
        Args:
            log_name: Title for the GUI log window (e.g. 'Task-1').
        """
        self.llm = llm_client
        self.tools = {t.name: t for t in tools}
        self.tool_definitions = [t.get_definition() for t in tools]
        self.workspace = workspace
        self.log_name = log_name
        self.log_file = None
        
        if self.workspace:
            self.log_file = self.workspace.logs_dir / "session.log"

    def _log_to_session(self, message: str, log_type: str = "INFO"):
        """Writes a message to the session-specific log file and GUI."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_msg = f"[{timestamp}] {message}"
        
        # Auto-detect tag if not provided or generic
        tag = log_type
        if "PROMPT" in message or "REQUEST" in message:
            tag = "PROMPT"
        elif "RESPONSE" in message:
            tag = "RESPONSE"
        elif "MODEL:" in message or "Agent (" in message:
            tag = "MODEL"
        elif "ERROR" in message or "FAILED" in message or "WARNING" in message:
            tag = "ERROR"
        elif "TOOL" in message:
            tag = "INFO"

        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(f"{full_msg}\n---\n")
                
        # GUI Log
        gui_manager.log(self.log_name, message, tag)
        if tag in ["PROMPT", "RESPONSE"]:
            gui_manager.separator(self.log_name)

    def run(self, prompt: str, max_steps: int = 30) -> str:
        """
        Executes a multi-turn reasoning and acting loop with session logging.
        """
        settings = get_dynamic_settings()
        from python_engine.core.job_manager import JobManager
        jm = JobManager()
        
        # Track if any tool was called in this entire loop
        any_tool_executed_in_session = False
        
        # Load from config
        system_instructions = settings.worker_system_prompt.format(
            log_name=self.log_name,
            tool_definitions=json.dumps(self.tool_definitions)
        )
        
        messages = [
            {"role": "system", "content": system_instructions},
            {"role": "user", "content": prompt}
        ]
        
        self._log_to_session(f"SYSTEM PROMPT:\n{system_instructions}")
        self._log_to_session(f"USER PROMPT:\n{prompt}")
        
        # History for loop detection
        recent_actions_hash = []
        
        for step in range(max_steps):
            logger.info(f"Agent Step {step+1}")
            self._log_to_session(f"STEP {step+1} START")
            
            # Update heartbeat
            if self.workspace:
                jm.heartbeat(self.workspace.session_id)
            
            # Log outgoing request context (Summary of messages)
            self._log_to_session(f"LLM REQUEST ({len(messages)} messages). Last message: {json.dumps(messages[-1], ensure_ascii=False)}")
            
            response = self.llm.chat_completion(messages, model=settings.default_agent_model)
            content = response.content
            model_name = response.metadata.get("model", "unknown-model")
            
            # --- Advanced Loop & Progress Monitoring ---
            # Trigger diagnostic every 5 steps or if hashing suggests a repeat
            import hashlib
            action_hash = hashlib.md5(content.strip().encode()).hexdigest()
            recent_actions_hash.append(action_hash)
            if len(recent_actions_hash) > 10: 
                recent_actions_hash.pop(0)

            should_check = False
            if step > 0 and step % 5 == 0:
                should_check = True
            if recent_actions_hash.count(action_hash) >= 2:
                should_check = True

            if should_check:
                from python_engine.core.monitor import ProgressMonitor
                monitor = ProgressMonitor(self.llm)
                diag = monitor.check_for_loop(messages + [{"role": "assistant", "content": content}])
                
                if diag.get("is_stuck"):
                    reason = diag.get("reason", "No reason provided")
                    fix = diag.get("suggested_fix", "Try a different approach")
                    msg = f"SYSTEM WARNING: Progress Monitor detected an unproductive state.\nREASON: {reason}\nADVICE: {fix}"
                    logger.warning(msg)
                    self._log_to_session(msg)
                    messages.append({"role": "user", "content": msg})
                    # If this is the second time we are stuck in a row, abort
                    if getattr(self, "_was_stuck_last_step", False):
                        return {"status": "FAILURE", "message": f"Persistent Unproductive State - {reason}"}
                    self._was_stuck_last_step = True
                else:
                    self._was_stuck_last_step = False

            self._log_to_session(f"MODEL: {model_name}", "MODEL")
            logger.info(f"Agent ({model_name}): {content}")
            self._log_to_session(f"LLM RESPONSE:\n{content}", "RESPONSE")
            
            messages.append({"role": "assistant", "content": content})
            
            # 1. Process ALL tool calls in the response first
            all_data = extract_all_json(content)
            tools_called = False
            
            for data in all_data:
                if not isinstance(data, dict): 
                    self._log_to_session(f"DEBUG: Found JSON but it is not a dict: {type(data)}")
                    continue
                
                # Handle multiple common formats:
                # 1. Standard: {"tool_name": "name", "parameters": {...}}
                # 2. Key-based: {"name": {...parameters...}} - common in some models
                tool_name = data.get("tool_name") or data.get("name")
                params = data.get("parameters") or data.get("arguments") or data.get("args")
                
                # Logic for Key-based format: If name is not a registered tool, 
                # check if any key in the dict matches a registered tool name.
                if tool_name not in self.tools:
                    for key in data.keys():
                        if key in self.tools:
                            tool_name = key
                            params = data[key]
                            break
                
                if tool_name in self.tools:
                    tools_called = True
                    try:
                        logger.info(f"Executing tool: {tool_name}")
                        # Ensure params is a dict
                        if not isinstance(params, dict):
                            params = {} # Fallback
                        
                        self._log_to_session(f"TOOL CALL: {tool_name}({params})")
                        
                        result = self.tools[tool_name].execute(**params)
                        any_tool_executed_in_session = True
                        self._log_to_session(f"TOOL RESULT:\n{result}")
                        messages.append({"role": "user", "content": f"Tool Output ({tool_name}): {result}"})
                    except TypeError as e:
                        msg = f"Error: Invalid parameters for tool '{tool_name}': {e}"
                        self._log_to_session(msg, "ERROR")
                        messages.append({"role": "user", "content": msg})
                else:
                    # IMPROVED FEEDBACK: Tell the worker what went wrong with the JSON
                    msg = f"Error: The JSON object provided does not match any registered tool. Available tools: {list(self.tools.keys())}. Please use the format: {{\"tool_name\": \"name\", \"parameters\": {{...}}}}"
                    self._log_to_session(msg, "WARNING")
                    messages.append({"role": "user", "content": msg})

            # 2. Check for the termination marker
            content_upper = content.upper()
            if "FINAL:" in content_upper:
                # LAZINESS CHECK: Did the agent actually DO something?
                if not any_tool_executed_in_session:
                    msg = "REJECTED: You claimed to be finished but did NOT use any tools. Please execute the task now."
                    self._log_to_session(msg)
                    messages.append({"role": "user", "content": msg})
                    continue

                idx = content_upper.find("FINAL:")
                result_text = content[idx + 6:].strip()
                
                status = "SUCCESS"
                if "FAILURE" in result_text.upper():
                    status = "FAILURE"
                
                self._log_to_session(f"TASK FINISHED WITH STATUS: {status}")
                return {"status": status, "message": result_text}
            
            if not tools_called:
                 msg = "You must either use a tool (JSON) or finish with 'FINAL: SUCCESS'. What is your next move?"
                 self._log_to_session(msg)
                 messages.append({"role": "user", "content": msg})

        return {"status": "TIMEOUT", "message": "Max steps reached."}
