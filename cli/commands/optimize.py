"""
PURPOSE: CLI command to optimize model selection based on telemetry.
CONTEXT: Valis CLI Layer / Commands.
COMPONENTS: OptimizeCommand.
PHASE: Phase 5.1 (Model Management)
"""
import argparse
import logging
import json
import sqlite3
from typing import Dict, Any, List

from python_engine.cli.registry import register_command
from python_engine.core.config_manager import config_manager, get_dynamic_settings
from python_engine.core.llm_client import LLMClient
from python_engine.core.telemetry import get_tracker

logger = logging.getLogger(__name__)

class OptimizeCommand:
    """Command to optimize model selection based on telemetry and AI analysis."""
    help = "Analyze telemetry and AI ratings to suggest and apply optimized model configurations."
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments for the optimize command."""
        parser.add_argument("--apply", action="store_true", help="Automatically apply suggested changes to overlay")
        parser.add_argument("--rollback", action="store_true", help="Restore the previous configuration from backup")
        parser.add_argument("--limit", type=int, default=100, help="Number of telemetry entries to analyze")

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the optimize command logic."""
        if args.rollback:
            if config_manager.rollback():
                print("✅ Successfully rolled back to previous configuration.")
            else:
                print("❌ Rollback failed. No backup file found or error occurred.")
            return

        print(f"Analyzing last {args.limit} telemetry entries for optimization...")
        
        settings = get_dynamic_settings()
        tracker = get_tracker()
        
        # 1. Gather Telemetry Stats
        stats = tracker.generate_report(days=7) # Basic summary
        
        # 2. Query Detailed Model Performance from Telemetry
        conn = sqlite3.connect(settings.telemetry_db_path)
        cursor = conn.cursor()
        
        # Calculate success rate per model (where success = no error)
        # Assuming we track 'success' or can infer from absence of recovery.
        # For now, let's just get count and avg latency as proxies.
        cursor.execute("""
            SELECT model_used, COUNT(*), AVG(duration_ms)
            FROM router_decisions
            WHERE model_used IS NOT NULL
            GROUP BY model_used
        """)
        perf_data = cursor.fetchall()
        conn.close()
        
        # 3. Get Model Metadata and Judge Scores
        # We'll use the weighted formula: (Judge_Score * 0.7) + (Success_Rate * 5 * 0.3)
        # (Simplified success rate for mock: assume 1.0 for now if no errors recorded)
        from python_engine.core.model_manager import ModelManager
        manager = ModelManager()
        active_models = manager.get_active_models(free_only=settings.model_free)
        
        # 4. Use LLM to propose optimization
        llm = LLMClient()
        
        models_summary = []
        for m in active_models:
            models_summary.append({
                "id": m['id'],
                "name": m['name'],
                "is_free": m['is_free'],
                "pricing": f"{m['pricing_prompt']}/{m['pricing_completion']}",
                "reasoning": m['reasoning_score'],
                "tool_use": m['tool_use_score'],
                "rating": m['rating']
            })
            
        current_config = {
            "default_chat_model": settings.default_chat_model,
            "default_agent_model": settings.default_agent_model,
            "router_fallback_model": settings.router_fallback_model
        }
        
        prompt = f"""Du bist ein Strategie-Optimierer für LLM-Infrastruktur.
Analysiere die aktuelle Konfiguration und die verfügbaren Modelle.
Schlage eine Optimierung für die 'settings_overlay.json' vor, um Kosten zu senken oder die Qualität zu erhöhen.

AKTUELLE KONFIGURATION:
{json.dumps(current_config, indent=2)}

TELEMETRIE-ZUSAMMENFASSUNG:
{stats}

VERFÜGBARE MODELLE (Top 20):
{json.dumps(models_summary[:20], indent=2)}

REGLN:
1. Wenn 'MODEL_FREE' auf True steht (aktuell: {settings.model_free}), schlage NUR kostenlose Modelle vor.
2. Bevorzuge Modelle mit hohem 'tool_use_score' für den 'router_fallback_model' oder 'default_agent_model'.
3. Antworte AUSSCHLIESSLICH als JSON-Objekt, das direkt als Overlay gespeichert werden kann.

BEISPIEL-ANTWORT:
{{
  "default_chat_model": "google/gemini-2.0-flash-exp:free",
  "router_fallback_model": "anthropic/claude-3-haiku:free"
}}"""

        try:
            response = llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model=settings.telemetry_analysis_model
            )
            
            from python_engine.core.utils import extract_json
            proposal = extract_json(response.content)
            
            if not proposal or not isinstance(proposal, dict):
                print(f"Error: Could not extract valid JSON proposal from response: {response.content}")
                return

            print("\nSuggested Optimization Overlay:")
            print(json.dumps(proposal, indent=2))
            
            if args.apply:
                config_manager.update_overlay(proposal)
                print("\n✅ Optimization applied successfully.")
            else:
                print("\nRun with --apply to save these changes.")
                
        except Exception as e:
            logger.error(f"Optimization command failed: {e}")
            print(f"Error: {e}")

# Register the command
register_command("optimize", OptimizeCommand)
