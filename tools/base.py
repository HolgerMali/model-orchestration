"""
PURPOSE: Base class for all agents tools.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: AgentTool.
PHASE: Phase 5.1 (Model Management)
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Type

class AgentTool(ABC):
    """
    Abstract base class for all tools.
    """
    name: str = "base_tool"
    description: str = "Base tool description"

    @abstractmethod
    def execute(self, **kwargs: Any) -> Any:
        """
        Executes the specific tool logic using provided arguments.
        """
        pass
        
    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        """
        Return the tool definition for LLM usage (schema).
        """
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {}, # Override in subclass
                "required": []
            }
        }
