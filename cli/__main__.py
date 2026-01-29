"""
PURPOSE: Main entry point for the CLI module.
CONTEXT: Valis CLI Layer.
COMPONENTS: run_cli.
PHASE: Phase 5.1 (Model Management)
"""
from python_engine.cli.bootstrap import run_cli
import sys
import os

# Ensure the package is in the path if run as a module
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

if __name__ == "__main__":
    run_cli()
