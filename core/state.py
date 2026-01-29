"""
PURPOSE: Persistence and management of session states and activity history.
CONTEXT: Valis Core Engine / Orchestration Layer.
COMPONENTS: StateManager.
PHASE: Phase 5.1 (Model Management)
"""
import json
import os
import logging
from dataclasses import asdict
from typing import Optional

from python_engine.core.types import SessionState, StepData, AgentMode
from python_engine.core.utils import ensure_directory, get_timestamp

logger = logging.getLogger(__name__)

class StateManager:
    """
    Handles the serialization and deserialization of session state objects to local storage.
    """
    def __init__(self, storage_dir: str = ".python_engine_state") -> None:
        """
        Initializes the StateManager with a target storage directory.
        """
        self.storage_dir = os.path.abspath(storage_dir)
        ensure_directory(self.storage_dir)

    def _get_file_path(self, session_id: str) -> str:
        """Returns the absolute file path for a session's JSON storage."""
        return os.path.join(self.storage_dir, f"{session_id}.json")

    def save_session(self, state: SessionState) -> None:
        """Save the session state to disk."""
        path = self._get_file_path(state.session_id)
        state.updated_at = get_timestamp()
        
        # Convert dataclass to dict
        data = asdict(state)
        # Handle Enum serialization
        data['mode'] = state.mode.value
        
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            logger.debug(f"Saved session {state.session_id} to {path}")
        except IOError as e:
            logger.error(f"Failed to save session {state.session_id}: {e}")
            raise

    def load_session(self, session_id: str) -> Optional[SessionState]:
        """Load session state from disk."""
        path = self._get_file_path(session_id)
        if not os.path.exists(path):
            return None
            
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Reconstruct objects
            # Handle Enum
            if 'mode' in data:
                data['mode'] = AgentMode(data['mode'])
                
            # Handle list of StepData
            if 'history' in data:
                data['history'] = [StepData(**step) for step in data['history']]
                
            return SessionState(**data)
        except (IOError, json.JSONDecodeError, TypeError) as e:
            logger.error(f"Failed to load session {session_id}: {e}")
            return None

    def list_sessions(self) -> list[str]:
        """
        Returns a list of all existing session IDs.
        
        Returns:
            A list of strings containing session IDs.
        """
        files = [
            f.replace(".json", "") 
            for f in os.listdir(self.storage_dir) 
            if f.endswith(".json")
        ]
        return files
