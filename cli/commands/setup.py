"""
PURPOSE: CLI command providing an interactive setup wizard for model configuration.
CONTEXT: Valis CLI Layer / Commands.
COMPONENTS: SetupCommand.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
import json
import logging
import questionary
from typing import Dict, Any, List

from python_engine.cli.registry import register_command
from python_engine.core.model_manager import ModelManager
from python_engine.core.config_manager import config_manager, get_dynamic_settings

logger = logging.getLogger(__name__)

class SetupCommand:
    """Interactive setup wizard to configure model roles."""
    help = "Run the interactive wizard to configure model roles and security profiles."
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments for the setup command."""
        # No extra arguments needed for the main wizard
        pass

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the setup wizard logic."""
        manager = ModelManager()
        settings = get_dynamic_settings()
        
        print("\n=== VALIS Python Engine Setup Wizard ===\n")
        
        # 1. Fetch relevant models (pre-sorted by score)
        models = manager.get_active_models(free_only=settings.model_free, sort_by_score=True)
        if not models:
            print("No models found. Please run 'models sync' first.")
            return

        # 3. Roles to configure
        roles = {
            "router_fallback_model": "Fallback Router (Low Latency / Reliable)",
            "default_chat_model": "Standard Chat (SimpleMode)",
            "default_agent_model": "Agent Loop (Tools / Reasoning)",
            "default_recovery_model": "Recovery / Error Analysis"
        }
        
        new_overlay = {}
        
        for key, label in roles.items():
            current_val = getattr(settings, key, None)
            
            # Create choices using unified formatter
            choices = []
            for m in models:
                choices.append(questionary.Choice(
                    title=manager.format_model_choice(m, current_val=current_val),
                    value=m['id']
                ))
            
            selection = questionary.select(
                f"\nSelect model for {label}:",
                choices=choices,
                default=current_val if any(c.value == current_val for c in choices) else None
            ).ask()
            
            if selection:
                new_overlay[key] = selection
        
        # 3b. Configure Tool Security Profiles
        print("\n--- Security Configuration ---")
        repl_profile = questionary.select(
            "Select security profile for Python Repl (Code Execution):",
            choices=[
                questionary.Choice("Strict (Math/Time only)", value="strict"),
                questionary.Choice("Standard (Default + JSON/Regex)", value="standard"),
                questionary.Choice("Data Science (+ Pandas/Numpy)", value="data_science"),
                questionary.Choice("Unsafe (Allow All Imports - DANGEROUS)", value="unsafe"),
            ],
            default=settings.repl_security_profile
        ).ask()
        
        if repl_profile:
            new_overlay["repl_security_profile"] = repl_profile
            
        # 4. Final Validation & Provider Redundancy Check
        SetupCommand._validate_redundancy(new_overlay, settings)
        
        if questionary.confirm("Save these settings and trigger hot-reload?").ask():
            # Apply to overlay via config_manager
            config_manager.update_overlay(new_overlay)
            print("\nSettings saved successfully! Hot-reload triggered.")
        else:
            print("\nSetup cancelled. No changes made.")

    @staticmethod
    def _validate_redundancy(new_settings: Dict[str, str], current_settings: Any) -> None:
        """
        Validates that the fallback model is from a different provider than the primary models 
        to ensure redundancy.
        """
        fallback = new_settings.get("router_fallback_model")
        if not fallback:
            return
            
        fallback_provider = fallback.split('/')[0] if '/' in fallback else fallback
        
        # Check against major roles
        roles_to_check = ["default_chat_model", "default_agent_model"]
        for role in roles_to_check:
            primary = new_settings.get(role) or getattr(current_settings, role)
            if not primary: continue
            
            primary_provider = primary.split('/')[0] if '/' in primary else primary
            
            if primary_provider == fallback_provider:
                print(f"\n[!] WARNING: Redundancy Alert!")
                print(f"Fallback model '{fallback}' belongs to the same provider as '{primary}' ({primary_provider}).")
                print("It is highly recommended to use a different provider for fallbacks to avoid cascading failures.\n")

# Register the command
register_command("setup", SetupCommand)
