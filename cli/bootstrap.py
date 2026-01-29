"""
PURPOSE: Bootstrap logic for the python_engine CLI.
CONTEXT: Valis CLI Layer.
COMPONENTS: run_cli, setup_logging.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
import sys
import logging
from python_engine.cli.registry import get_commands, register_command

# Import commands to ensure they are registered
# In a real dynamic system, this might scan directories.
from python_engine.cli.commands import run, models, optimize, setup

def setup_logging(verbose: bool = False) -> None:
    """Configures the logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def run_cli() -> None:
    """Main entry point for the CLI that orchestrates parser setup and command dispatch."""
    parser = argparse.ArgumentParser(
        prog="python_engine",
        description="Orchestrator Engine for Moltbot (Python)"
    )
    
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Load and register commands
    # (Future: dynamic loading)
    # For now, we assume commands register themselves when imported or we register them here
    # Example: register_command('run', run_module)
    
    commands = get_commands()
    for name, module in commands.items():
        cmd_parser = subparsers.add_parser(name, help=f"Run {name} command")
        module.register_arguments(cmd_parser)
        
    # If no arguments, print help
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(1)
        
    args = parser.parse_args()
    
    setup_logging(args.verbose)
    
    if args.command in commands:
        try:
            commands[args.command].run(args)
        except Exception as e:
            logging.error(f"Command '{args.command}' failed: {e}", exc_info=True)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)
