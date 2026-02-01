#!/usr/bin/env python3
"""
Entry point for python_engine.
"""
import sys
import os
from dotenv import load_dotenv

# Ensure the package is in the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

if __name__ == "__main__":
    load_dotenv()
    from python_engine.cli.bootstrap import run_cli
    run_cli()
