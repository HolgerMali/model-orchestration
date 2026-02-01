"""
PURPOSE: Tool for searching the local models database with cost and free-tier constraints.
CONTEXT: Valis Core Engine / Tools Layer.
COMPONENTS: ModelSearchTool.
PHASE: Phase 6 (Task Management)
"""
import sqlite3
import logging
from typing import Dict, Any, List, Optional
from python_engine.tools.base import AgentTool
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class ModelSearchTool(AgentTool):
    name = "model_search"
    description = "Search for available LLM models in the local database by criteria (free, reasoning, cost)."

    def execute(self, query: str = "", max_cost_per_1m: Optional[float] = None, min_reasoning: float = 0.0) -> str:
        """
        Queries the models.db for suitable models.
        Respects global MODEL_FREE setting and max_cost parameter.
        """
        try:
            conn = sqlite3.connect(settings.models_db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Base Query
            sql = "SELECT id, name, reasoning_score, tool_use_score, pricing_prompt, is_free FROM models WHERE is_active = 1"
            params = []
            
            # 1. Enforce Global Free Strategy
            if settings.model_free:
                sql += " AND is_free = 1"
            
            # 2. Apply Cost Constraint
            if max_cost_per_1m is not None:
                sql += " AND pricing_prompt <= ?"
                params.append(max_cost_per_1m / 1000000.0) # Convert from 1M rate to raw
            
            # 3. Apply Quality Constraint
            if min_reasoning > 0:
                sql += " AND reasoning_score >= ?"
                params.append(min_reasoning)
            
            # 4. Search Keyword
            if query:
                sql += " AND (id LIKE ? OR name LIKE ?)"
                params.append(f"%{query}%")
                params.append(f"%{query}%")
                
            sql += " ORDER BY reasoning_score DESC LIMIT 10"
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            conn.close()
            
            if not rows:
                return f"No models found matching your criteria (Global MODEL_FREE={settings.model_free})."
                
            results = []
            for r in rows:
                price = "FREE" if r['is_free'] else f"${r['pricing_prompt']*1000000:.2f}/1M"
                results.append(f"- {r['id']} | Price: {price} | Reasoning: {r['reasoning_score']} | Tools: {r['tool_use_score']}")
                
            return "Recommended models based on your requirements:\n" + "\n".join(results)
            
        except Exception as e:
            logger.error(f"ModelSearch failed: {e}")
            return f"Error searching models: {e}"

    @classmethod
    def get_definition(cls) -> Dict[str, Any]:
        return {
            "name": cls.name,
            "description": cls.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keyword (e.g., 'gpt', 'claude')"},
                    "max_cost_per_1m": {"type": "number", "description": "Maximum cost in USD per 1 million tokens"},
                    "min_reasoning": {"type": "number", "description": "Minimum reasoning score (0.0 to 5.0)"}
                }
            }
        }
