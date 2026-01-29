"""
PURPOSE: Low-level utility functions for file system operations and formatting.
CONTEXT: Valis Core Engine / Utility Layer.
COMPONENTS: ensure_directory, get_timestamp, format_timestamp, sanitize_filename.
PHASE: Phase 5.1 (Model Management)
"""
import os
import time
import logging
from datetime import datetime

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
