"""
PURPOSE: Main Orchestrator for coordinating agents, tools, and recovery flows.
CONTEXT: Valis Core Engine / Orchestration Layer.
COMPONENTS: Orchestrator.
PHASE: Phase 5.1 (Model Management)
"""
import uuid
import logging
from typing import Optional

from python_engine.core.types import SessionState, AgentMode
from python_engine.core.state import StateManager
from python_engine.core.llm_client import LLMClient
from python_engine.core.pipeline import DecisionPipeline
from python_engine.core.agents import SimpleRunner, AgentLoop
from python_engine.core.recovery import RecoveryAgent
from python_engine.tools.file_write import FileWriteTool

logger = logging.getLogger(__name__)

class Orchestrator:
    """
    Coordinates the execution of agents, tools, and recovery processes.
    """
    def __init__(self, session_id: Optional[str] = None) -> None:
        """
        Initializes the Orchestrator with an optional session ID.
        """
        self.state_manager = StateManager()
        self.session_id = session_id or str(uuid.uuid4())
        
        # Load or create state
        self.state = self.state_manager.load_session(self.session_id)
        if not self.state:
            self.state = SessionState(session_id=self.session_id)
            
        self.llm_client = LLMClient()
        self.pipeline = DecisionPipeline(self.llm_client)
        self.recovery = RecoveryAgent(self.llm_client)
        
        # Tools registration
        self.tools = [
            FileWriteTool()
        ]

    def run(self, prompt: str, force_simple: bool = False) -> None:
        """
        Executes the high-level orchestration flow for a given prompt.
        
        Args:
            prompt: User input to be processed.
            force_simple: If True, skips the decision pipeline and uses SimpleRunner.
        """
        print(f"--- Session: {self.session_id} ---")
        
        try:
            # 1. Decide Mode
            if force_simple:
                mode = AgentMode.EXECUTION
                logger.info("Mode forced to SIMPLE execution.")
            else:
                mode = self.pipeline.decide_mode(prompt)
                logger.info(f"Pipeline decided mode: {mode.value}")

            self.state.mode = mode
            self.state_manager.save_session(self.state)

            # 2. Execute Runner
            if mode == AgentMode.EXECUTION:
                runner = SimpleRunner(self.llm_client)
                result = runner.run(prompt)
            else:
                # Agent Loop (Planning/Complex)
                print("Starting Agent Loop...")
                runner = AgentLoop(self.llm_client, self.tools)
                result = runner.run(prompt)

            print(f"\nFinal Result:\n{result}\n")
            
            # Save success (conceptually)
            self.state_manager.save_session(self.state)

        except Exception as e:
            logger.error(f"Execution failed: {e}", exc_info=True)
            print(f"\n! Error occurred: {e}")
            
            # 3. Recovery
            print("Attempting recovery analysis...")
            recovery_plan = self.recovery.recover(e, context=prompt)
            print(f"Recovery Plan Suggestion:\n{recovery_plan}")
            
            # Save state even on error
            self.state_manager.save_session(self.state)
