"""
PURPOSE: Specialized tool for updating the Markdown task list (plan.md).
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: TaskUpdateTool.
PHASE: Phase 6 (Task Management)
"""
import logging
from typing import Dict, Any
from pathlib import Path
from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class TaskUpdateTool(AgentTool):
    name = "task_update"
    description = "Mark a task as completed in 'todo/plan.md'. Provide the Task ID."

    def execute(self, task_id: str) -> str:
        """
        Updates [ ] to [x] for a specific task ID in todo/plan.md.
        """
        try:
            # Plan is always in todo/plan.md relative to session root
            base_dir = settings.allowed_read_paths[0]
            plan_path = (base_dir / settings.workspace_todo_name / "plan.md").resolve()
            
            # Security Check
            is_allowed = False
            for allowed_dir in settings.allowed_read_paths:
                if allowed_dir == plan_path or allowed_dir in plan_path.parents:
                    is_allowed = True
                    break

            if not is_allowed:
                 return f"Error: Path {plan_path} is outside of allowed directories."

            if not plan_path.exists():
                return f"Error: plan.md not found in {settings.workspace_todo_name}/ folder."

            content = plan_path.read_text(encoding='utf-8')
            lines = content.splitlines()
            updated = False
            new_lines = []

            # Simple logic: Find line starting with [ ] and containing the ID
            for line in lines:
                if f"[ ] {task_id}:" in line or f"[ ] {task_id} :" in line:
                    line = line.replace("[ ]", "[x]", 1)
                    updated = True
                new_lines.append(line)

            if updated:
                plan_path.write_text("\n".join(new_lines), encoding='utf-8')
                return f"Successfully marked task {task_id} as completed."
            else:
                return f"Task {task_id} not found or already completed."

        except Exception as e:
            logger.error(f"TaskUpdate failed: {e}")
            return f"Error updating task: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "The ID of the task to complete (e.g. '1' or '1.1')"
                    }
                },
                "required": ["task_id"]
            }
        }
