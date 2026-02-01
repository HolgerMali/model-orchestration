"""
PURPOSE: Manages session-specific workspace hierarchy and isolation.
CONTEXT: Valis Core Engine / Workspace Layer.
COMPONENTS: WorkspaceManager.
PHASE: Phase 6 (Task Management)
"""
import os
import logging
from pathlib import Path
from typing import Dict, List, Optional
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class WorkspaceManager:
    """
    Handles creation and management of isolated session workspaces.
    Structure:
    workspace/{session_id}/
        todo/      -> Task lists (plan.json, plan.md)
        knowledge/ -> Shared data and acquired information
        output/    -> Final artifacts
        logs/      -> Agent-specific execution logs
    """
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.root = settings.workspace_root / session_id
        self.todo_dir = self.root / settings.workspace_todo_name
        self.knowledge_dir = self.root / settings.workspace_knowledge_name
        self.output_dir = self.root / settings.workspace_output_name
        self.logs_dir = self.root / settings.workspace_logs_name
        
        self._setup_workspace()

    def _setup_workspace(self):
        """Creates the directory structure for the session."""
        for directory in [self.todo_dir, self.knowledge_dir, self.output_dir, self.logs_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        logger.info(f"Workspace initialized for session {self.session_id} at {self.root}")

    def get_path(self, category: str) -> Path:
        """Returns the path for a specific category (todo, knowledge, output, logs)."""
        mapping = {
            "todo": self.todo_dir,
            "knowledge": self.knowledge_dir,
            "output": self.output_dir,
            "logs": self.logs_dir
        }
        return mapping.get(category, self.root)

    def write_todo_plan(self, plan_data: Dict):
        """Writes the machine-readable plan.json to the todo directory."""
        import json
        plan_path = self.todo_dir / "plan.json"
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, indent=4)
        logger.debug(f"Plan saved to {plan_path}")

    def write_todo_md(self, markdown_content: str):
        """Writes the human-readable plan.md to the todo directory."""
        md_path = self.todo_dir / "plan.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        logger.debug(f"Plan (MD) saved to {md_path}")
