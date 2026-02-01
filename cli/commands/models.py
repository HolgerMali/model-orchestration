"""
PURPOSE: CLI command to manage and synchronize LLM models.
CONTEXT: Valis CLI Layer / Commands.
COMPONENTS: ModelsCommand.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
import logging
from python_engine.cli.registry import register_command
from python_engine.core.model_manager import ModelManager

logger = logging.getLogger(__name__)

class ModelsCommand:
    """Command to manage LLM models."""
    help = "Synchronize, list, and inspect available LLM models and their AI-grounded ratings."
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments and subcommands for the models command."""
        subparsers = parser.add_subparsers(dest="subcommand", help="Models subcommands")
        
        sync_parser = subparsers.add_parser("sync", help="Sync models from OpenRouter (respects MODEL_FREE setting for AI-eval)")
        sync_parser.add_argument("--force", action="store_true", help="Force sync regardless of daily limit")
        
        list_parser = subparsers.add_parser("list", help="List active models")
        list_parser.add_argument("--all", action="store_true", help="Show all models (ignore model_free setting)")
        list_parser.add_argument("--tools", action="store_true", help="Only show models with native tool support")

        inspect_parser = subparsers.add_parser("inspect", help="Inspect detailed model metadata")
        inspect_parser.add_argument("id", help="Model ID to inspect")

        config_parser = subparsers.add_parser("config", help="Show current model-role configuration")

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the models command logic based on the specified subcommand."""
        manager = ModelManager()
        import json
        
        if args.subcommand == "sync":
            print("Checking for model updates...")
            count = manager.sync_if_needed(force=args.force)
            if count > 0:
                print(f"Done. Synced {count} models.")
            else:
                print("No sync required. Use --force to override.")
            
        elif args.subcommand == "list":
            from python_engine.core.config_manager import get_dynamic_settings
            dyn_settings = get_dynamic_settings()
            
            show_free_only = dyn_settings.model_free and not args.all
            
            models = manager.get_active_models(
                free_only=show_free_only,
                sort_by_score=True
            )
            
            # Additional CLI filter: Tools
            if args.tools:
                models = [m for m in models if float(m.get('native_tool_score') or 0) >= 3]

            print(f"\n{'ID':<45} | {'$/1M':<7} | {'Ctx':<5} | {'Rate':<5} | {'AI-Rating (R/T)':<15} | {'Tools'}")
            print("-" * 105)
            for m in models:
                print(manager.format_model_choice(m))
            print(f"\nShown: {len(models)} models (Filter: {'Free-Only' if show_free_only else 'All'})\n")
                
        elif args.subcommand == "config":
            from python_engine.core.config_manager import get_dynamic_settings
            s = get_dynamic_settings()
            print("\n=== Current Model Configuration ===\n")
            print(f"Fallback Router:  {s.router_fallback_model}")
            print(f"Standard Chat:    {s.default_chat_model}")
            print(f"Agent Loop:       {s.default_agent_model}")
            print(f"Recovery:         {s.default_recovery_model}")
            print(f"\nFree-Only Mode:   {s.model_free}")
            print("====================================\n")

        elif args.subcommand == "inspect":
            m = manager.get_model(args.id)
            if not m:
                print(f"Model '{args.id}' not found.")
                return
            
            print(f"\n--- MODEL INSPECTION: {m['id']} ---")
            print(f"Name:        {m['name']}")
            print(f"Description: {m['description'][:100]}...")
            if m.get('description_de'):
                print(f"Deutsch:     {m['description_de']}")
            
            print(f"\nTECHNICAL SPECS:")
            print(f"Context:     {m['context_length']} tokens")
            print(f"Pricing:     {m['pricing']}")
            print(f"Arch:        {m['architecture']}")
            print(f"Parameters:  {m['supported_parameters']}")
            
            print(f"\nAI EVALUATION (Grounded):")
            print(f"Reasoning:   {m['reasoning_score']}/5.0")
            print(f"Tool Use:    {m['tool_use_score']}/5.0")
            print(f"Hints:       {m.get('hints_de', 'N/A')}")
            print(f"Last Eval:   {m['last_evaluated']}")
            print("-" * 40)
        else:
            print("Invalid models subcommand. Use 'sync', 'list', or 'inspect'.")

# Register the command
register_command("models", ModelsCommand)
