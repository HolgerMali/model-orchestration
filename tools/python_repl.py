"""PURPOSE: Tool for executing Python code safely (REPL style).
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: PythonReplTool.
PHASE: Phase 5.1 (Model Management) """
import ast
import sys
import io
import contextlib
import logging
import signal
import traceback
from typing import Dict, Any, List, Optional

from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class PythonReplTool(AgentTool):
    name = "python_repl"
    description = "Execute Python code. Stateful (remembers variables). Good for math, data analysis, logic."

    def __init__(self):
        self.globals = {}
        self.locals = {}

    def _check_safety(self, code: str) -> Optional[str]:
        """
        Parses code via AST to check for forbidden imports or constructs.
        Returns None if safe, else error message.
        """
        if settings.repl_security_profile == "unsafe":
            return None

        allowed_modules = set(settings.get_repl_allowed_modules()) 
        
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return f"Syntax Error: {e}"

        for node in ast.walk(tree):
            # Check Imports
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [alias.name.split('.')[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        modules = [node.module.split('.')[0]]
                
                for m in modules:
                    if m not in allowed_modules:
                        return f"Security Error: Import of '{m}' is not allowed in '{settings.repl_security_profile}' profile."

            # Check for dangerous builtins calls (naive check)
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in ['open', 'eval', 'exec', 'compile', 'input', 'exit', 'quit', '__import__']:
                        return f"Security Error: Function '{node.func.id}' is forbidden."
                        
        return None

    def _timeout_handler(self, signum, frame):
        raise TimeoutError("Execution timed out.")

    def execute(self, code: str) -> str:
        """
        Executes the provided Python code.
        """
        # 1. Sanitize
        error = self._check_safety(code)
        if error:
            return error

        # 2. Setup IO Capture
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        # 3. Execution
        try:
            # Set timeout
            signal.signal(signal.SIGALRM, self._timeout_handler)
            signal.alarm(settings.repl_timeout)

            with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stderr_capture):
                try:
                    # Execute in persistent context
                    exec(code, self.globals, self.locals)
                except Exception:
                    # Capture runtime errors
                    traceback.print_exc()
            
            signal.alarm(0) # Disable alarm

        except TimeoutError:
            return f"Error: Code execution timed out after {settings.repl_timeout} seconds."
        except Exception as e:
            signal.alarm(0)
            return f"System Error: {e}"
        finally:
            signal.alarm(0) # Ensure alarm is off

        output = stdout_capture.getvalue()
        errors = stderr_capture.getvalue()

        result = ""
        if output:
            result += f"STDOUT:\n{output}\n"
        if errors:
            result += f"STDERR:\n{errors}\n"
            
        if not result:
            result = "Code executed successfully (no output)."

        return result.strip()

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string", 
                        "description": "Python code to execute"
                    }
                },
                "required": ["code"]
            }
        }
