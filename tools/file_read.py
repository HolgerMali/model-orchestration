"""
PURPOSE: Tool for reading content from files with path validation.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: FileReadTool.
PHASE: Phase 5.1 (Model Management)
"""
import os
import logging
from typing import Dict, Any
from pathlib import Path

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class FileReadTool(AgentTool):
    name = "file_read"
    description = "Read content from a file. Validates that the path is within allowed directories."

    def execute(self, file_path: str) -> str:
        """
        Reads the content of the specified file path.
        Validates that the path is within allowed directories.
        Relative paths are resolved against the primary allowed directory.
        """
        try:
            # Sandbox-Base: Use the first allowed path as root for relative paths
            base_dir = settings.allowed_read_paths[0]
            
            p = Path(file_path)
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
                logger.warning(f"Blocked read attempt to unauthorized path: {target_path}")
                return f"Error: Path {file_path} is outside of allowed directories."

            if not target_path.exists():
                return f"Error: File {file_path} does not exist."
            
            if not target_path.is_file():
                return f"Error: Path {file_path} is not a file."

            # Read logic
            with target_path.open('r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"Read from file: {target_path}")
            return content
            
        except Exception as e:
            logger.error(f"Failed to read from {file_path}: {e}")
            return f"Error reading file: {e}"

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
                        "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
            }
        }
