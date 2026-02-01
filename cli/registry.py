"""
PURPOSE: Command Registry for the python_engine CLI.
CONTEXT: Valis CLI Layer.
COMPONENTS: CommandProtocol, register_command, get_commands.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
from typing import Callable, Dict, Protocol

class CommandProtocol(Protocol):
    """Protocol that all CLI commands must adhere to."""
    help: str = ""

    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Register arguments for the command."""
        ...
    
    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Execute the command logic."""
        ...

_COMMANDS: Dict[str, CommandProtocol] = {}

def register_command(name: str, command_module: CommandProtocol) -> None:
    """
    Registers a new command module into the global command registry.
    """
    _COMMANDS[name] = command_module

def get_commands() -> Dict[str, CommandProtocol]:
    """
    Retrieves all registered command modules.
    """
    return _COMMANDS
