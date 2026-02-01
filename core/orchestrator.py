"""
PURPOSE: Main Orchestrator for coordinating agents, tools, and recovery flows.
CONTEXT: Valis Core Engine / Orchestration Layer.
COMPONENTS: Orchestrator.
PHASE: Phase 6 (Task Management)
"""
import uuid
import logging
from datetime import datetime
from typing import Optional, Dict

from python_engine.core.types import SessionState, AgentMode
from python_engine.core.state import StateManager
from python_engine.core.llm_client import LLMClient
from python_engine.core.pipeline import DecisionPipeline
from python_engine.core.agents import SimpleRunner, AgentLoop
from python_engine.core.recovery import RecoveryAgent
from python_engine.core.workspace import WorkspaceManager
from python_engine.core.job_manager import JobManager
from python_engine.core.config import settings

from python_engine.tools.file_write import FileWriteTool
from python_engine.tools.file_read import FileReadTool
from python_engine.tools.list_directory import ListDirectoryTool
from python_engine.tools.file_search import FileSearchTool
from python_engine.tools.web_scrape import WebScrapeTool
from python_engine.tools.shell_command import ShellCommandTool
from python_engine.tools.python_repl import PythonReplTool
from python_engine.tools.model_search import ModelSearchTool
from python_engine.tools.task_update import TaskUpdateTool
from python_engine.core.gui import gui_manager

logger = logging.getLogger(__name__)

class Orchestrator:
    """
    Coordinates the execution of agents, tools, and recovery processes.
    Manages session isolation and task planning.
    """
    def __init__(self, session_id: Optional[str] = None) -> None:
        """
        Initializes the Orchestrator with a unique session and workspace.
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.state_manager = StateManager()
        
        # 1. Initialize Workspace & Jobs
        self.workspace = WorkspaceManager(self.session_id)
        self.job_manager = JobManager()
        
        # 0. Start GUI if enabled
        if settings.open_log_windows:
            gui_manager.start()
            gui_manager.log("Orchestrator", f"Session {self.session_id} started.")
            
            # Load previous history if available
            log_path = self.workspace.logs_dir / "session.log"
            if log_path.exists():
                try:
                    content = log_path.read_text(encoding="utf-8")
                    if content:
                        gui_manager.log("Orchestrator", f"\n--- PREVIOUS SESSION HISTORY ---\n{content}\n--- HISTORY END ---\n")
                except Exception as e:
                    logger.warning(f"Could not load session history: {e}")
        
        # Update security paths for this session's isolation
        
        # Update security paths for this session's isolation
        session_root = self.workspace.root
        settings.allowed_read_paths = [session_root]
        settings.allowed_write_paths = [session_root]
        
        # Load or create state
        self.state = self.state_manager.load_session(self.session_id)
        if not self.state:
            self.state = SessionState(session_id=self.session_id)
            
        self.llm_client = LLMClient()
        self.pipeline = DecisionPipeline(self.llm_client)
        self.recovery = RecoveryAgent(self.llm_client)
        
        # Tools registration (Removed TaskUpdateTool from Worker access)
        self.tools = [
            FileWriteTool(),
            FileReadTool(),
            ListDirectoryTool(),
            FileSearchTool(),
            WebScrapeTool(),
            ShellCommandTool(),
            PythonReplTool(),
            ModelSearchTool()
        ]

    def _get_existing_plan(self) -> Optional[str]:
        """Checks if a plan already exists in the workspace."""
        plan_path = self.workspace.todo_dir / "plan.md"
        if plan_path.exists():
            return plan_path.read_text(encoding='utf-8')
        return None

    def _update_plan_locally(self, agent_output: str):
        """
        Python logic to update the plan.md based on agent's final report.
        Strictly internal, no LLM involved in the writing process.
        """
        import re
        plan_path = self.workspace.todo_dir / "plan.md"
        if not plan_path.exists(): return

        content = plan_path.read_text(encoding='utf-8')
        lines = content.splitlines()
        new_lines = []
        
        # Extract potential IDs from agent output (e.g. "Task 1.1" or just "1.1")
        # Matches: "Task 1", "Schritt 2.1", "ID 3", "Task: 4"
        found_ids = re.findall(r"(?:Task|Schritt|ID|Punkt)?[:\s]*(\d+(?:\.\d+)?)", agent_output, re.IGNORECASE)
        # Remove duplicates while preserving order
        unique_ids = list(dict.fromkeys(found_ids))
        
        updated_any = False
        for line in lines:
            updated_line = line
            # Check if this line is an uncompleted task
            if "[ ]" in line:
                for fid in unique_ids:
                    # Look for the ID followed by a separator or at end of "header" part
                    # Matches "[ ] 1:", "[ ] 1.1 -", "[ ] Task 1"
                    if re.search(rf"\[ \] .*?\b{re.escape(fid)}\b", line):
                        updated_line = line.replace("[ ]", "[x]", 1)
                        updated_any = True
                        break
            new_lines.append(updated_line)
            
        if updated_any:
            plan_path.write_text("\n".join(new_lines), encoding='utf-8')
            logger.info(f"Local plan updated for task IDs: {unique_ids}")

    def _create_initial_plan(self, prompt: str, error_context: str = "") -> bool:
        """
        Uses the LLM to create or update a task list in JSON format.
        """
        logger.info("Generating/Updating task plan (Architect Mode)...")
        
        replan_str = ""
        if error_context:
            current_plan = ""
            plan_path = self.workspace.todo_dir / "plan.json"
            if plan_path.exists():
                current_plan = plan_path.read_text(encoding='utf-8')
            
            replan_str = f"\n### RE-PLANNING NEEDED\nERROR_CONTEXT: {error_context}\nCURRENT_PLAN: {current_plan}"

        architect_prompt = settings.orchestrator_architect_prompt.format(
            user_prompt=prompt,
            replan_context=replan_str
        )
        
        # GUI Logging
        if settings.open_log_windows:
            gui_manager.log("Orchestrator", f"ARCHITECT REQUEST (Re-plan: {bool(error_context)})", "INFO")
            gui_manager.log("Orchestrator", architect_prompt, "PROMPT")

        # Manual logging to file
        log_file = self.workspace.logs_dir / "session.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] ARCHITECT REQUEST (Re-plan: {bool(error_context)}):\n{architect_prompt}\n---\n")

        # Use a smarter model for planning if possible
        response = self.llm_client.chat_completion(
            messages=[{"role": "user", "content": architect_prompt}],
            model=settings.default_architect_model
        )
        
        model_used = response.metadata.get("model", settings.default_architect_model)

        if settings.open_log_windows:
            gui_manager.log("Orchestrator", f"ARCHITECT MODEL: {model_used}", "MODEL")
            gui_manager.log("Orchestrator", response.content, "RESPONSE")

        from python_engine.core.utils import extract_json
        plan_data = extract_json(response.content)
        
        if not plan_data or "steps" not in plan_data:
            logger.error(f"Failed to parse Architect JSON response from {model_used}.")
            if settings.open_log_windows:
                gui_manager.log("Orchestrator", f"CRITICAL Error: Architect ({model_used}) failed to return valid JSON.", "ERROR")
            return False
            
        # Enrich steps with status if not present (preserve status if re-planning)
        for step in plan_data["steps"]:
            if "status" not in step:
                step["status"] = "pending"
            
        self.workspace.write_todo_plan(plan_data)
        
        # Update Markdown View
        md_lines = [f"# Plan: {plan_data.get('project_name', 'Task')}\n"]
        for step in plan_data["steps"]:
            status_box = "[x]" if step.get("status") == "completed" else "[ ]"
            md_lines.append(f"{status_box} {step['step_id']}: {step['title']}")
        
        # Use os.linesep or explicit \n to ensure formatting
        self.workspace.write_todo_md("\n".join(md_lines) + "\n")
        
        if settings.open_log_windows:
            gui_manager.log("Orchestrator", f"Architect ({model_used}) confirmed and finalized the execution plan.", "SUCCESS")
            gui_manager.separator("Orchestrator")

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] PLAN UPDATED (Model: {model_used})\n---\n")
            
        return True

    def run(self, prompt: str, force_simple: bool = False) -> None:
        """
        Executes the high-level orchestration flow with dynamic re-planning.
        """
        self.original_prompt = prompt
        print(f"--- Session: {self.session_id} ---")
        
        if settings.open_log_windows:
            gui_manager.log("Orchestrator", f"NEW SESSION STARTED: {self.session_id}", "INFO")
            gui_manager.log("Orchestrator", f"USER PROMPT: {prompt}", "PROMPT")
            gui_manager.separator("Orchestrator")

        # Register Job in DB
        self.job_manager.register_job(
            session_id=self.session_id, 
            prompt=prompt, 
            model=settings.default_agent_model
        )
        
        try:
            # 1. Decide Mode
            if force_simple:
                mode = AgentMode.EXECUTION
            else:
                mode = self.pipeline.decide_mode(prompt)

            self.state.mode = mode
            
            # 2. Planning Phase
            plan_path = self.workspace.todo_dir / "plan.json"
            if mode == AgentMode.PLANNING and not plan_path.exists():
                if not self._create_initial_plan(prompt):
                    return
            elif plan_path.exists():
                print(f"Resuming with existing plan from plan.json.")

            # 3. Execute Runner
            if mode == AgentMode.EXECUTION:
                runner = SimpleRunner(self.llm_client, workspace=self.workspace)
                result = runner.run(prompt)
                print(f"\nFinal Result:\n{result}\n")
            else:
                # --- CONTROLLER LOOP ---
                print("Starting Architect-led Execution...")
                
                while True:
                    # Load Plan
                    import json
                    if not plan_path.exists(): break
                    plan_data = json.loads(plan_path.read_text(encoding='utf-8'))
                    
                    # Find next pending task
                    current_step = None
                    for step in plan_data.get("steps", []):
                        if step.get("status") != "completed":
                            current_step = step
                            break
                    
                    if not current_step:
                        print("All architected tasks finished! 🎉")
                        result = "Success"
                        break
                        
                    step_id = current_step['step_id']
                    print(f"\n>>> Executing Step {step_id}: {current_step['title']}")
                    
                    # Worker Execution with Retries
                    success = False
                    retries = 0
                    max_retries = 2
                    error_log = ""
                    
                    while retries <= max_retries:
                        worker = AgentLoop(self.llm_client, self.tools, workspace=self.workspace, log_name=f"Worker-{step_id}")
                        
                        # Full Architect-provided Prompt
                        worker_prompt = current_step['worker_prompt']
                        if error_log:
                            worker_prompt += f"\n\n### PREVIOUS ATTEMPT FAILED\n{error_log}\nTry to fix this."

                        worker_result_data = worker.run(worker_prompt, max_steps=15)
                        status = worker_result_data.get("status")
                        worker_msg = worker_result_data.get("message", "")
                        
                        if status == "SUCCESS":
                            success = True
                            break
                        else:
                            retries += 1
                            error_log = f"Error: {worker_msg}"
                            print(f"  ⚠️ Attempt {retries} failed: {status}")
                    
                    if success:
                        # Mark as done in JSON
                        current_step["status"] = "completed"
                        self.workspace.write_todo_plan(plan_data)
                        
                        # Update MD View
                        md_content = self.workspace.get_path("todo").joinpath("plan.md").read_text(encoding='utf-8')
                        from python_engine.core.utils import update_plan_task_status
                        new_md = update_plan_task_status(md_content, str(step_id), "[x]")
                        self.workspace.write_todo_md(new_md)
                    else:
                        # --- DYNAMIC RE-PLANNING ---
                        print(f"❌ Step {step_id} failed permanently. Triggering Re-Planning...")
                        if settings.open_log_windows:
                            gui_manager.log("Orchestrator", f"Step {step_id} failed. Calling Architect for Re-Planning...", "WARNING")
                        
                        if self._create_initial_plan(self.original_prompt, error_context=error_log):
                            print("🔄 Plan has been updated by the Architect. Continuing...")
                            continue # Loop again with new plan
                        else:
                            print("CRITICAL: Re-planning failed.")
                            break

            self.job_manager.update_status(self.session_id, "COMPLETED")
            if settings.open_log_windows:
                gui_manager.log("Orchestrator", "WORKFLOW COMPLETE", "SUCCESS")
                gui_manager.keep_alive()

        except Exception as e:
            logger.error(f"Execution failed: {e}", exc_info=True)
            self.job_manager.update_status(self.session_id, "FAILED", error=str(e))
            print(f"\n! Error occurred: {e}")
            
            # Recovery
            print("Attempting recovery analysis...")
            recovery_plan = self.recovery.recover(e, context=prompt)
            print(f"Recovery Plan Suggestion:\n{recovery_plan}")
            
            # Save state even on error
            self.state_manager.save_session(self.state)
            
            if settings.open_log_windows:
                gui_manager.log("Orchestrator", f"EXECUTION FAILED: {e}", "ERROR")
                gui_manager.keep_alive()