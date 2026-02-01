"""
PURPOSE: Tool for listing directory contents safely.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: ListDirectoryTool.
PHASE: Phase 5.1 (Model Management)
"""
import os
import logging
from typing import Dict, Any, List
from pathlib import Path

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class ListDirectoryTool(AgentTool):
    name = "list_directory"
    description = "List files and directories in a given path. Path must be allowed."

    def execute(self, directory_path: str = ".") -> str:
        """
        Lists content of a directory.
        Relative paths are resolved against the primary allowed directory.
        """
        try:
            # Sandbox-Base: Use the first allowed path as root for relative paths
            base_dir = settings.allowed_read_paths[0]
            
            p = Path(directory_path)
            if not p.is_absolute():
                target_path = (base_dir / p).resolve()
            else:
                target_path = p.resolve()
            
            # Path Traversal Protection
            is_allowed = False
            for allowed_dir in settings.allowed_read_paths:
                # Check if allowed_dir is a parent of target_path or equal to it
                if allowed_dir == target_path or allowed_dir in target_path.parents:
                    is_allowed = True
                    break
            
            if not is_allowed:
                logger.warning(f"Blocked list attempt to unauthorized path: {target_path}")
                return f"Error: Path {directory_path} is outside of allowed directories."

            if not target_path.exists():
                return f"Error: Directory {directory_path} does not exist."
            
            if not target_path.is_dir():
                return f"Error: Path {directory_path} is not a directory."

            items = []
            with os.scandir(target_path) as it:
                for entry in it:
                    type_str = "<DIR>" if entry.is_dir() else "<FILE>"
                    items.append(f"{type_str:<7} {entry.name}")
            
            # Sort for deterministic output
            items.sort()
            
            return f"Contents of {target_path}:\n" + "\n".join(items)
            
        except Exception as e:
            logger.error(f"Failed to list directory {directory_path}: {e}")
            return f"Error listing directory: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "directory_path": {
                        "type": "string", 
                        "description": "The directory path to list (default: '.')"
                    }
                },
                "required": ["directory_path"]
            }
        }
