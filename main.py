#!/usr/bin/env python3
"""
Entry point for python_engine.
"""
import sys
import os

# Ensure the package is in the python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

def load_env_file():
    """Simple .env loader to avoid external dependencies."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                # Remove quotes if present
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                # Only set if not already set (shell takes precedence)
                if key not in os.environ:
                    os.environ[key] = value

if __name__ == "__main__":
    load_env_file()
    from python_engine.cli.bootstrap import run_cli
    run_cli()
