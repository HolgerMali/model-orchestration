"""
PURPOSE: Performance and decision tracking for router efficiency analysis.
CONTEXT: Valis Core Engine / Telemetry Layer.
COMPONENTS: TelemetryTracker, RouterDecision.
PHASE: Phase 5.1 (Model Management)
"""
import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass, asdict
import hashlib

from python_engine.core.types import AgentMode
from python_engine.core.config_manager import get_dynamic_settings

logger = logging.getLogger(__name__)


@dataclass
class RouterDecision:
    """Record of a single router decision."""
    timestamp: str
    prompt_hash: str  # SHA256 hash for privacy
    prompt_preview: str  # First 100 chars
    decision: str  # "EXECUTION" or "PLANNING"
    decision_path: str  # e.g., "rule_1_simple_questions", "rule_6_llm_fallback"
    duration_ms: float
    llm_called: bool  # True if fallback was used
    model_used: Optional[str] = None  # NEW: Track which model was used
    prompt_tokens: int = 0  # NEW: Input tokens used
    completion_tokens: int = 0  # NEW: Output tokens used
    total_tokens: int = 0  # NEW: Total tokens (prompt + completion)


class TelemetryTracker:
    """
    Persistence layer for router decisions and performance metrics.
    """
    def __init__(self, db_path: Optional[Path] = None) -> None:
        """
        Initializes the TelemetryTracker with a database path.
        """
        settings = get_dynamic_settings()
        self.db_path = db_path or settings.telemetry_db_path
        self._init_database()
    
    def _init_database(self) -> None:
        """Initializes the telemetry database schema if it doesn't exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS router_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                prompt_hash TEXT NOT NULL,
                prompt_preview TEXT NOT NULL,
                decision TEXT NOT NULL,
                decision_path TEXT NOT NULL,
                duration_ms REAL NOT NULL,
                llm_called INTEGER NOT NULL,
                model_used TEXT,
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0
            )
        """)
        
        # Create index on timestamp for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp 
            ON router_decisions(timestamp)
        """)
        
        conn.commit()
        conn.close()
    
    def record_decision(
        self,
        prompt: str,
        decision: AgentMode,
        decision_path: str,
        duration_ms: float,
        llm_called: bool,
        model_used: Optional[str] = None,
        usage: Optional[Dict[str, int]] = None
    ) -> None:
        """
        Records a single router decision to the database.
        """
        try:
            # Extract token counts
            prompt_tokens = usage.get('prompt_tokens', 0) if usage else 0
            completion_tokens = usage.get('completion_tokens', 0) if usage else 0
            total_tokens = usage.get('total_tokens', 0) if usage else 0
            
            # Hash prompt for privacy
            prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
            
            # Privacy Masking for Preview
            import re
            # Mask common keys (sk-...) and emails
            safe_preview = prompt[:100]
            safe_preview = re.sub(r'sk-[a-zA-Z0-9]{20,}', '[API-KEY]', safe_preview)
            safe_preview = re.sub(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', '[EMAIL]', safe_preview)
            
            record = RouterDecision(
                timestamp=datetime.now().isoformat(),
                prompt_hash=prompt_hash,
                prompt_preview=safe_preview,
                decision=decision.value,
                decision_path=decision_path,
                duration_ms=duration_ms,
                llm_called=llm_called,
                model_used=model_used,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens
            )
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO router_decisions 
                (timestamp, prompt_hash, prompt_preview, decision, decision_path, duration_ms, llm_called, model_used, prompt_tokens, completion_tokens, total_tokens)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.timestamp,
                record.prompt_hash,
                record.prompt_preview,
                record.decision,
                record.decision_path,
                record.duration_ms,
                int(record.llm_called),
                record.model_used,
                record.prompt_tokens,
                record.completion_tokens,
                record.total_tokens
            ))
            
            conn.commit()
            conn.close()
            logger.debug(f"Telemetry recorded: {decision.value} ({duration_ms:.2f}ms)")
            
        except Exception as e:
            logger.error(f"Failed to record telemetry to {self.db_path}: {e}", exc_info=True)
    
    def generate_report(self, days: int = 7, ai_analysis: bool = False) -> str:
        """Generate a human-readable telemetry report."""
        settings = get_dynamic_settings()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        # Try to attach models database for cost calculation
        models_db = settings.models_db_path
        has_models_db = models_db.exists()
        if has_models_db:
            try:
                cursor.execute(f"ATTACH DATABASE '{models_db}' AS models_db")
            except Exception as e:
                logger.warning(f"Could not attach models database: {e}")
                has_models_db = False
        
        # Total classifications
        cursor.execute("""
            SELECT COUNT(*) FROM router_decisions
            WHERE timestamp >= ?
        """, (cutoff_date,))
        total_count = cursor.fetchone()[0]
        
        if total_count == 0:
            return f"Router Telemetry Report (Last {days} days)\n{'='*50}\nNo classification data available."
        
        # Fast path vs smart path
        cursor.execute("""
            SELECT COUNT(*) FROM router_decisions
            WHERE timestamp >= ? AND llm_called = 0
        """, (cutoff_date,))
        fast_path_count = cursor.fetchone()[0]
        
        smart_path_count = total_count - fast_path_count
        
        # Rule distribution
        cursor.execute("""
            SELECT decision_path, COUNT(*) as count
            FROM router_decisions
            WHERE timestamp >= ?
            GROUP BY decision_path
            ORDER BY count DESC
        """, (cutoff_date,))
        rule_distribution = cursor.fetchall()
        
        # Top fallback prompts (if using fallback frequently)
        cursor.execute("""
            SELECT prompt_preview, COUNT(*) as count
            FROM router_decisions
            WHERE timestamp >= ? AND decision_path = 'rule_6_llm_fallback'
            GROUP BY prompt_hash
            ORDER BY count DESC
            LIMIT 5
        """, (cutoff_date,))
        top_fallback_prompts = cursor.fetchall()
        
        # Model distribution
        cursor.execute("""
            SELECT model_used, COUNT(*) as count, AVG(duration_ms) as avg_latency, SUM(total_tokens) as total_tokens
            FROM router_decisions
            WHERE timestamp >= ? AND llm_called = 1
            GROUP BY model_used
            ORDER BY count DESC
        """, (cutoff_date,))
        model_stats = cursor.fetchall()
        
        # Total tokens and precise cost if models DB is available
        if has_models_db:
            cursor.execute("""
                SELECT 
                    SUM(t.prompt_tokens), 
                    SUM(t.completion_tokens), 
                    SUM(t.total_tokens),
                    SUM(t.prompt_tokens * COALESCE(m.pricing_prompt, 0) + 
                        t.completion_tokens * COALESCE(m.pricing_completion, 0)) as cost
                FROM router_decisions t
                LEFT JOIN models_db.models m ON t.model_used = m.id
                WHERE t.timestamp >= ?
            """, (cutoff_date,))
        else:
            cursor.execute("""
                SELECT SUM(prompt_tokens), SUM(completion_tokens), SUM(total_tokens), NULL
                FROM router_decisions
                WHERE timestamp >= ?
            """, (cutoff_date,))
            
        token_totals = cursor.fetchone()
        
        conn.close()
        
        # Build report
        report = []
        report.append(f"Router Telemetry Report (Last {days} days)")
        report.append("=" * 50)
        report.append(f"Total Classifications: {total_count:,}")
        report.append(f"Fast Path (Heuristics): {fast_path_count:,} ({fast_path_count/total_count*100:.1f}%)")
        report.append(f"Smart Path (LLM Fallback): {smart_path_count:,} ({smart_path_count/total_count*100:.1f}%)")
        report.append("")
        if model_stats:
            report.append("")
            report.append("Model Usage Distribution (LLM Fallback):")
            for model_name, count, avg_lat, tokens in model_stats:
                model_display = model_name or "Unknown"
                report.append(f"  {model_display}: {count:,} calls | Avg: {avg_lat:.0f}ms | Tokens: {tokens:,}")

        if token_totals and token_totals[2]:
            report.append("")
            report.append("Token Cost Analysis (Estimated):")
            p_tokens, c_tokens, total, precise_cost = token_totals
            
            report.append(f"  Total Tokens: {total:,} ({p_tokens:,} in / {c_tokens:,} out)")
            
            if precise_cost is not None:
                report.append(f"  Precise Cost (from DB): ${precise_cost:.4f}")
            else:
                # Fallback to simple estimation if DB not available
                est_cost = (total / 1_000_000) * 0.25
                report.append(f"  Estimated Cost (Haiku Fallback): ${est_cost:.4f}")
        
        if top_fallback_prompts:
            report.append("")
            report.append("Top 5 Fallback Prompts (Heuristic Gaps):")
            for i, (prompt, count) in enumerate(top_fallback_prompts, 1):
                report.append(f"  {i}. \"{prompt}...\" ({count} times)")
        
        # Recommendations
        report.append("")
        report.append("Recommendations:")
        
        recommendations = []
        
        if smart_path_count / total_count > 0.1:
            recommendations.append("  ⚠️ High fallback rate (>10%): Analyze top fallback prompts to add new heuristic rules.")
            recommendations.append("     Adding new keywords could reduce LLM costs significantly.")
        
        if fast_path_count / total_count > 0.9:
            recommendations.append("  ✅ Excellent heuristic coverage (>90%). Minimal LLM overhead.")
            
        if any(stat[3] > 100000 for stat in model_stats if stat[0]): # > 100k tokens
             recommendations.append("  💡 High token usage: Consider if a smaller model or more aggressive prompt trimming is possible.")

        if not recommendations:
            recommendations.append("  - Keep monitoring telemetry for emerging patterns.")
            
        report.extend(recommendations)

        if ai_analysis:
            report.append("")
            report.append("AI ENHANCED RECOMMENDATIONS:")
            try:
                from python_engine.core.llm_client import LLMClient
                client = LLMClient()
                settings = get_dynamic_settings()
                
                analysis_prompt = f"""Analysiere diese Telemetrie-Statistiken und schlage konkrete Optimierungen vor.
Beachte insbesondere:
- Heuristik-Lücken (Top Fallback Prompts)
- Kosten (Tokenverbrauch)
- Latenz pro Modell

STATISTIKEN:
{chr(10).join(report)}"""
                
                response = client.chat_completion(
                    messages=[{"role": "user", "content": analysis_prompt}],
                    model=settings.telemetry_analysis_model
                )
                report.append(response.content)
            except Exception as e:
                logger.error(f"AI telemetry analysis failed: {e}")
                report.append(f"  Error during AI analysis: {e}")
        
        return "\n".join(report)


# Global instance
_tracker = None


def get_tracker() -> TelemetryTracker:
    """Get the global telemetry tracker instance."""
    global _tracker
    if _tracker is None:
        _tracker = TelemetryTracker()
    return _tracker


# CLI interface
if __name__ == "__main__":
    import sys
    
    if "--report" in sys.argv:
        days = 30
        if "--days" in sys.argv:
            idx = sys.argv.index("--days")
            if idx + 1 < len(sys.argv):
                try:
                    days = int(sys.argv[idx + 1])
                except ValueError:
                    pass
        
        tracker = get_tracker()
        print(tracker.generate_report(days=days))
    else:
        print("Usage: python -m python_engine.core.telemetry --report [--days N]")
