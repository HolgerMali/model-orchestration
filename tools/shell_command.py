"""
PURPOSE: Tool for executing allowed shell commands.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: ShellCommandTool.
PHASE: Phase 5.1 (Model Management)
"""
import logging
import subprocess
import shlex
from typing import Dict, Any

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class ShellCommandTool(AgentTool):
    name = "shell_command"
    description = "Execute a shell command. Strict allowlist enforced."

    def execute(self, command: str) -> str:
        """
        Executes a shell command after validation.
        """
        try:
            # 1. Parse Command safely
            try:
                parts = shlex.split(command)
            except ValueError:
                return "Error: Invalid command format."
            
            if not parts:
                return "Error: Empty command."
                
            binary = parts[0]
            
            # 2. Security Check (Blocklist)
            if binary in settings.shell_blocked_commands:
                 return f"Error: Command '{binary}' is explicitly blocked."
                 
            # 3. Security Check (Allowlist)
            # If allowlist is defined, binary MUST be in it.
            if settings.shell_allowed_commands:
                if binary not in settings.shell_allowed_commands:
                    return f"Error: Command '{binary}' is not in the allowlist."
            
            # 4. Execute
            logger.info(f"Executing shell command: {command}")
            
            # Enforce execution in the workspace root for isolation
            cwd = str(settings.allowed_write_paths[0]) if settings.allowed_write_paths else None
            
            # Capture output
            result = subprocess.run(
                parts, 
                capture_output=True, 
                text=True, 
                timeout=30, # Execution timeout
                cwd=cwd
            )
            
            output = result.stdout
            if result.stderr:
                output += f"\nSTDERR:\n{result.stderr}"
                
            if result.returncode != 0:
                output += f"\n(Exit Code: {result.returncode})"
                
            return output

        except subprocess.TimeoutExpired:
            return "Error: Command timed out."
        except FileNotFoundError:
            return f"Error: Command '{binary}' not found on system."
        except Exception as e:
            logger.error(f"Shell execution failed: {e}")
            return f"Error executing shell command: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The shell command to execute"
                    }
                },
                "required": ["command"]
            }
        }
