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
    help = "Execute the agent orchestration pipeline to process a prompt or resume a session."
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments for the run command."""
        parser.add_argument("prompt", nargs="?", help="The prompt to send to the agent")
        parser.add_argument("--session", help="Resume an existing session by ID")
        parser.add_argument("--simple", action="store_true", help="Force simple run (no agent loop)")

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the run command logic."""
        prompt = args.prompt
        session_id = args.session
        
        # If no prompt but session provided, we try to load the last prompt for that session
        if not prompt and session_id:
            from python_engine.core.job_manager import JobManager
            jm = JobManager()
            existing_jobs = jm.get_jobs(session_id=session_id)
            if existing_jobs:
                prompt = existing_jobs[0]['prompt']
                print(f"Resuming session: {session_id}")
                print(f"Original Prompt: {prompt}")
            else:
                print(f"Error: Session {session_id} not found in database.")
                return
        elif not prompt and not session_id:
            print("Error: You must provide either a prompt or a --session ID.")
            return

        if prompt:
            print(f"Starting python_engine with prompt: {prompt}")
        
        if args.simple:
            print("Mode: Simple Run (Forced)")
        
        # Connect to Orchestrator
        from python_engine.core.orchestrator import Orchestrator
        
        orchestrator = Orchestrator(session_id=session_id)
        orchestrator.run(prompt=prompt or "Continue current plan", force_simple=args.simple)

# Register the command
register_command("run", RunCommand)
