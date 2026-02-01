"""
PURPOSE: Tool for searching text patterns within files (Grep-like).
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: FileSearchTool.
PHASE: Phase 6 (Task Management)
"""
import os
import logging
import re
from typing import Dict, Any, List
from pathlib import Path

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class FileSearchTool(AgentTool):
    name = "file_search"
    description = "Search for a text pattern in files within a directory (recursive)."

    def execute(self, path: str, pattern: str, case_sensitive: bool = False) -> str:
        """
        Searches for a regex pattern in files.
        Relative paths are resolved against the primary allowed directory.
        """
        try:
            # Sandbox-Base: Use the first allowed path as root for relative paths
            base_dir = settings.allowed_read_paths[0]
            
            p = Path(path)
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
                return f"Error: Path {path} is outside of allowed directories."

            if not target_path.exists():
                return f"Error: Path {path} does not exist."

            # Compile regex
            flags = 0 if case_sensitive else re.IGNORECASE
            try:
                regex = re.compile(pattern, flags)
            except re.error as e:
                return f"Error: Invalid regex pattern: {e}"

            matches = []
            match_count = 0
            MAX_MATCHES = 100 # Prevent token explosion
            
            # Determine files to search
            files_to_scan = []
            if target_path.is_file():
                files_to_scan.append(target_path)
            else:
                for root, _, files in os.walk(target_path):
                    for file in files:
                        files_to_scan.append(Path(root) / file)

            for file_p in files_to_scan:
                try:
                    with file_p.open('r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        for i, line in enumerate(lines):
                            if regex.search(line):
                                try:
                                    rel_display = file_p.relative_to(target_path)
                                except ValueError:
                                    rel_display = file_p.name
                                matches.append(f"{rel_display}:{i+1}: {line.strip()[:200]}")
                                match_count += 1
                                if match_count >= MAX_MATCHES:
                                    matches.append("... (Max matches reached)")
                                    break
                except Exception:
                    # Ignore read errors (perms, binary)
                    continue
                
                if match_count >= MAX_MATCHES:
                    break
            
            if not matches:
                return f"No matches found for '{pattern}' in {path}."
            
            return f"Found {match_count} matches in {path}:\n" + "\n".join(matches)

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return f"Error during search: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Directory or file to search in"
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Regex pattern to search for"
                    },
                    "case_sensitive": {
                        "type": "boolean",
                        "description": "Default false"
                    }
                },
                "required": ["path", "pattern"]
            }
        }