"""
PURPOSE: Tool for writing content to files with automatic backup functionality.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: FileWriteTool.
PHASE: Phase 5.1 (Model Management)
"""
import os
import shutil
import logging
from typing import Dict, Any
from pathlib import Path

from python_engine.tools.base import AgentTool
from python_engine.core.utils import ensure_directory, get_timestamp
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class FileWriteTool(AgentTool):
    name = "file_write"
    description = "Write content to a file. Creates a backup if file exists. Paths must be within allowed directories."

    def execute(self, file_path: str, content: str) -> str:
        """
        Writes the provided content to the specified file path. 
        Creates a time-stamped backup if the file already exists.
        Validates that the path is within allowed directories.
        """
        try:
            # Sandbox-Base: Use the first allowed path as root for relative paths
            base_dir = settings.allowed_write_paths[0]
            
            p = Path(file_path)
            if not p.is_absolute():
                target_path = (base_dir / p).resolve()
            else:
                target_path = p.resolve()
            
            # Path Traversal Protection
            is_allowed = False
            for allowed_dir in settings.allowed_write_paths:
                # Check if allowed_dir is a parent of target_path or equal to it
                if allowed_dir == target_path or allowed_dir in target_path.parents:
                    is_allowed = True
                    break
            
            if not is_allowed:
                logger.warning(f"Blocked write attempt to unauthorized path: {target_path}")
                return f"Error: Path {file_path} is outside of allowed directories."

            # Hard Block for todo directory
            if "/todo/" in str(target_path) or str(target_path).endswith("/todo"):
                logger.warning(f"Blocked write attempt to protected system directory: {target_path}")
                return "Error: Writing to the 'todo/' directory is forbidden for Worker Agents. Only the Controller can update the plan."

            ensure_directory(os.path.dirname(str(target_path)))
            
            # Backup logic
            if target_path.exists():
                timestamp = int(get_timestamp())
                backup_path = target_path.with_suffix(f"{target_path.suffix}.{timestamp}.bak")
                shutil.copy2(target_path, backup_path)
                logger.info(f"Created backup: {backup_path}")

            # Write logic
            with target_path.open('w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"Wrote to file: {target_path}")
            return f"Successfully wrote to {file_path}"
            
        except Exception as e:
            logger.error(f"Failed to write to {file_path}: {e}")
            return f"Error writing file: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string", 
                        "description": "The path to the file to write"
                    },
                    "content": {
                        "type": "string",
                        "description": "The content to write"
                    }
                },
                "required": ["file_path", "content"]
            }
        }
