"""
PURPOSE: Low-level utility functions for file system operations and formatting.
CONTEXT: Valis Core Engine / Utility Layer.
COMPONENTS: ensure_directory, get_timestamp, format_timestamp, sanitize_filename.
PHASE: Phase 5.1 (Model Management)
"""
import os
import time
import logging
import json
import re
from datetime import datetime
from typing import Any, Optional, Dict

logger = logging.getLogger(__name__)

def ensure_directory(path: str) -> None:
    """
    Ensures that a directory exists at the specified path, creating it if necessary.
    """
    if not os.path.exists(path):
        try:
            os.makedirs(path)
        except OSError as e:
            logger.error(f"Failed to create directory {path}: {e}")
            raise

def get_timestamp() -> float:
    """Get current timestamp."""
    return time.time()

def format_timestamp(ts: float) -> str:
    """Format timestamp to ISO string."""
    return datetime.fromtimestamp(ts).isoformat()

def sanitize_filename(name: str) -> str:
    """Sanitize a string to be safe for filenames."""
    return "".join(c for c in name if c.isalnum() or c in (' ', '.', '_', '-')).strip()

def extract_json(text: str) -> Optional[Any]:
    """
    Robustly extracts and parses the first JSON object or array found in a string.
    """
    results = extract_all_json(text)
    return results[0] if results else None

def extract_all_json(text: str) -> list[Any]:
    """
    Extracts all JSON objects and arrays from a string using a robust state machine
    that correctly handles braces nested within strings.
    """
    results = []
    stack = [] # Stores ('{', start_index) or ('[', start_index)
    in_string = False
    escape = False
    
    for i, char in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif char == '\\':
                escape = True
            elif char == '"':
                in_string = False
            continue
            
        # Not in string
        if char == '"':
            in_string = True
            continue
            
        if char in ('{', '['):
            stack.append((char, i))
        elif char in ('}', ']'):
            if stack:
                opening, start_idx = stack[-1]
                if (opening == '{' and char == '}') or (opening == '[' and char == ']'):
                    stack.pop()
                    if not stack:
                        # Top-level JSON found
                        json_candidate = text[start_idx:i+1]
                        try:
                            results.append(json.loads(json_candidate))
                        except json.JSONDecodeError:
                             # Try simple fixes like unescaped newlines in strings
                            try:
                                fixed = json_candidate.replace('\n', '\\n').replace('\r', '\\r')
                                results.append(json.loads(fixed))
                            except:
                                pass
    return results

def get_next_open_task(markdown_content: str) -> Optional[Dict[str, str]]:
    """
    Parses the markdown plan and returns the first open task.
    Format expected: [ ] ID: Description
    """
    import re
    # Matches "[ ] 1: Description" or "[ ] 1.1: Description"
    pattern = re.compile(r'^\s*\[ \]\s*([0-9.]+)\s*[:\-]\s*(.+)$', re.MULTILINE)
    match = pattern.search(markdown_content)
    if match:
        return {
            "id": match.group(1).strip(),
            "description": match.group(2).strip()
        }
    return None

def update_plan_task_status(markdown_content: str, task_id: str, status: str = "[x]") -> str:
    """
    Updates the status of a specific task ID in the markdown content.
    """
    import re
    # Look for [ ] ID: or [ ] ID - 
    # We want to replace the [ ] with [x] (or whatever status passed)
    # Be careful to match the specific ID
    pattern = re.compile(rf'^(\s*)\[ \]\s*{re.escape(task_id)}\s*([:\-])', re.MULTILINE)
    
    return pattern.sub(rf'\1{status} {task_id} \2', markdown_content)
