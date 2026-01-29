"""
PURPOSE: CLI command to execute the agent orchestration pipeline.
CONTEXT: Valis CLI Layer / Commands.
COMPONENTS: RunCommand.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
import sys
from python_engine.cli.registry import register_command

class RunCommand:
    """Command to run the agent orchestrator."""
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments for the run command."""
        parser.add_argument("prompt", help="The prompt to send to the agent")
        parser.add_argument("--simple", action="store_true", help="Force simple run (no agent loop)")

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the run command logic."""
        print(f"Starting python_engine with prompt: {args.prompt}")
        if args.simple:
            print("Mode: Simple Run (Forced)")
        
        # Connect to Orchestrator
        from python_engine.core.orchestrator import Orchestrator
        
        # We could allow session_id as an arg in future
        orchestrator = Orchestrator()
        orchestrator.run(prompt=args.prompt, force_simple=args.simple)

# Register the command
register_command("run", RunCommand)
