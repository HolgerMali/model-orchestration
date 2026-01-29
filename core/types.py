"""
PURPOSE: Centralized type definitions and data models for python_engine.
CONTEXT: Valis Core Engine / Data Layer.
COMPONENTS: AgentMode, LLMResponse, StepData, SessionState.
PHASE: Phase 5.1 (Model Management)
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any

class AgentMode(Enum):
    """
    Defines the primary operational modes of the agent lifecycle.
    """
    PLANNING = "planning"
    EXECUTION = "execution"
    VERIFICATION = "verification"

@dataclass
class LLMResponse:
    content: str
    usage: Dict[str, int] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class StepData:
    step_id: int
    input_prompt: str
    output: str
    tools_used: List[str] = field(default_factory=list)
    timestamp: float = 0.0

@dataclass
class SessionState:
    session_id: str
    history: List[StepData] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    mode: AgentMode = AgentMode.PLANNING
    updated_at: float = 0.0
