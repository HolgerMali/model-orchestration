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

from python_engine.tools.base import AgentTool
from python_engine.core.utils import ensure_directory, get_timestamp, format_timestamp

logger = logging.getLogger(__name__)

class FileWriteTool(AgentTool):
    name = "file_write"
    description = "Write content to a file. Creates a backup if file exists."

    def execute(self, file_path: str, content: str) -> str:
        """
        Writes the provided content to the specified file path. 
        Creates a time-stamped backup if the file already exists.
        
        Args:
            file_path: The destination path for the file.
            content: The text content to write.
            
        Returns:
            A success or error message string.
        """
        abs_path = os.path.abspath(file_path)
        ensure_directory(os.path.dirname(abs_path))
        
        # Backup logic
        if os.path.exists(abs_path):
            timestamp = int(get_timestamp())
            backup_path = f"{abs_path}.{timestamp}.bak"
            try:
                shutil.copy2(abs_path, backup_path)
                logger.info(f"Created backup: {backup_path}")
            except Exception as e:
                return f"Error creating backup: {e}"

        # Write logic
        try:
            with open(abs_path, 'w', encoding='utf-8') as f:
                f.write(content)
            logger.info(f"Wrote to file: {abs_path}")
            return f"Successfully wrote to {file_path}"
        except Exception as e:
            logger.error(f"Failed to write to {abs_path}: {e}")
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
