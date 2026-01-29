"""
PURPOSE: Standard package entry point for python -m python_engine.
CONTEXT: Valis CLI Layer.
COMPONENTS: N/A
PHASE: Phase 5.1 (Model Management)
"""
from python_engine.cli.bootstrap import run_cli
from python_engine.main import load_env_file
import sys
import os

# Ensure the parent directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if __name__ == "__main__":
    load_env_file()
    run_cli()
