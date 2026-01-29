"""
PURPOSE: Manages LLM model discovery, synchronization, and local persistence.
CONTEXT: Valis Core Engine / Model Management Layer.
COMPONENTS: ModelManager, ModelEvaluator.
PHASE: Phase 5.1 (Model Management)
"""
import sqlite3
import json
import logging
import urllib.request
import hashlib
import math
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class ModelManager:
    """
    Manages LLM model discovery, persistence, and metadata.
    Syncs with OpenRouter API and stores data in a local SQLite database.
    """
    
    def __init__(self, db_path: Optional[Path] = None) -> None:
        """
        Initializes the ModelManager with an optional database path.
        """
        self.db_path = db_path or settings.models_db_path
        self._init_db()
        
    def _init_db(self) -> None:
        """Initializes the models database schema."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS models (
                id TEXT PRIMARY KEY,
                name TEXT,
                provider TEXT, -- Extracted from ID prefix
                description TEXT,
                context_length INTEGER,
                pricing TEXT, -- JSON
                pricing_prompt REAL DEFAULT 0, -- Direct access for filtering/sorting
                architecture TEXT, -- JSON
                supported_parameters TEXT, -- JSON
                top_provider TEXT, -- JSON
                raw_json TEXT,
                content_hash TEXT,
                
                -- Scores
                native_tool_score REAL DEFAULT 0, -- 0 or 3 (Hard Heuristic)
                context_score REAL DEFAULT 0, -- log10(ctx)/2 (Hard Heuristic)
                tool_use_score REAL DEFAULT 0, -- Re-scored by AI (Soft Eval)
                reasoning_score REAL DEFAULT 0, -- Calculated by AI (Soft Eval)
                
                description_de TEXT,
                hints_de TEXT,
                is_free BOOLEAN,
                is_active BOOLEAN DEFAULT 1,
                last_updated TEXT,
                last_evaluated TEXT
            )
        """)
        
        conn.commit()
        conn.close()
        
    def sync_if_needed(self, force: bool = False) -> int:
        """
        Syncs models only if they haven't been updated in the last 24 hours or if forced.
        
        Returns:
            The number of models synced.
        """
        if not force:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT MAX(last_updated) FROM models")
            last_sync = cursor.fetchone()[0]
            conn.close()
            
            if last_sync:
                last_sync_dt = datetime.fromisoformat(last_sync)
                if (datetime.now() - last_sync_dt).days < 1:
                    logger.info("Models database is up to date (last sync < 24h). Skipping sync.")
                    return 0
        
        return self.sync_from_openrouter()

    def sync_from_openrouter(self) -> int:
        """
        Fetches models from OpenRouter and updates the local database.
        
        Returns:
            The number of models fetched.
        """
        url = "https://openrouter.ai/api/v1/models"
        logger.info(f"Syncing models from {url}...")
        
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode('utf-8'))
                models = data.get('data', [])
                
                self._update_models(models)
                logger.info(f"Successfully synced {len(models)} models.")
                return len(models)
        except Exception as e:
            logger.error(f"Failed to sync models: {e}")
            raise

    def _update_models(self, models_data: List[Dict[str, Any]]) -> None:
        """
        Inserts or updates model records in the local database using technical metadata.
        
        Args:
            models_data: A list of dictionaries containing raw model data from the API.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("UPDATE models SET is_active = 0")
        
        now = datetime.now().isoformat()
        
        for item in models_data:
            try:
                m_id = item.get('id')
                if not m_id: continue
                
                name = item.get('name', 'Unknown Model')
                
                # Robust extraction with skeleton fallbacks
                desc = item.get('description', '')
                ctx = item.get('context_length', 0)
                pricing = item.get('pricing', {})
                arch = item.get('architecture', {})
                params = item.get('supported_parameters', [])
                top_p = item.get('top_provider', {})
                
                # Hard Heuristic: Provider Detection
                provider = m_id.split('/')[0] if '/' in m_id else 'unknown'
                
                # Hard Heuristic: Pricing & Free Status
                p_prompt = float(pricing.get('prompt', 0))
                p_compl = float(pricing.get('completion', 0))
                is_free = p_prompt == 0
                
                # Hard Heuristic: Native Tool Score
                # 0: None, 3: Supported by parameters
                native_tool_score = 3.0 if any(p in params for p in ["tools", "functions", "function_calling"]) else 0.0
                
                # Hard Heuristic: Context Score (log-normalized)
                context_score = math.log10(ctx) / 2.0 if ctx > 0 else 0.0
                
                # Validation: Modality & Pricing
                is_active = 1
                modalities = arch.get('modality', '')
                if modalities and 'text->text' not in modalities and '->text' not in modalities:
                    is_active = 0
                if p_prompt < 0 or p_compl < 0:
                    is_active = 0

                raw_json_str = json.dumps(item)
                c_hash = hashlib.md5(raw_json_str.encode('utf-8')).hexdigest()
                
                cursor.execute("SELECT content_hash FROM models WHERE id = ?", (m_id,))
                old_row = cursor.fetchone()
                
                if old_row and old_row[0] == c_hash:
                    cursor.execute("UPDATE models SET is_active = ? WHERE id = ?", (is_active, m_id,))
                    continue

                cursor.execute("""
                    INSERT INTO models (
                        id, name, provider, description, context_length, 
                        pricing, pricing_prompt, architecture, supported_parameters, 
                        top_provider, raw_json, content_hash, is_free, is_active, 
                        last_updated, native_tool_score, context_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name,
                        provider=excluded.provider,
                        description=excluded.description,
                        context_length=excluded.context_length,
                        pricing=excluded.pricing,
                        pricing_prompt=excluded.pricing_prompt,
                        architecture=excluded.architecture,
                        supported_parameters=excluded.supported_parameters,
                        top_provider=excluded.top_provider,
                        raw_json=excluded.raw_json,
                        content_hash=excluded.content_hash,
                        is_free=excluded.is_free,
                        is_active=excluded.is_active,
                        last_updated=excluded.last_updated,
                        native_tool_score=excluded.native_tool_score,
                        context_score=excluded.context_score
                """, (
                    m_id, name, provider, desc, ctx,
                    json.dumps(pricing), p_prompt, json.dumps(arch), 
                    json.dumps(params), json.dumps(top_p),
                    raw_json_str, c_hash, 1 if is_free else 0, is_active, now,
                    native_tool_score, context_score
                ))
            except Exception as e:
                logger.error(f"Failed to process model item {item.get('id', 'unknown')}: {e}")
                continue
            
        conn.commit()
        conn.close()
        
        self.evaluate_outdated_models()

    def evaluate_outdated_models(self) -> None:
        """
        Identifies active models missing AI evaluation and triggers the AI Grounded Evaluation.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Global Enrichment: Evaluate ALL active models irrespective of model_free setting
        query = """
            SELECT id, name, description, supported_parameters, raw_json
            FROM models 
            WHERE is_active = 1 AND (last_evaluated IS NULL OR last_evaluated < last_updated)
        """
            
        cursor.execute(query)
        outdated = [dict(r) for r in cursor.fetchall()]
        conn.close()
        
        if not outdated:
            logger.info("All models are up to date with evaluations.")
            return

        logger.info(f"Starting AI grounded evaluation for {len(outdated)} models...")
        evaluator = ModelEvaluator()
        evaluator.evaluate_batch(outdated)

    def get_model(self, model_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves complete metadata for a specific model by its ID.
        
        Args:
            model_id: Unique identifier for the model.
            
        Returns:
            Dictionary with model metadata or None if not found.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM models WHERE id = ?", (model_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_active_models(self, free_only: bool = False, sort_by_score: bool = False) -> List[Dict[str, Any]]:
        """
        Lists all active models with optional filtering and scoring-based sorting.
        
        Args:
            free_only: If True, only free models are included.
            sort_by_score: If True, results are sorted by the AI/Heuristic combined score.
            
        Returns:
            A list of model metadata dictionaries.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM models WHERE is_active = 1"
        if free_only:
            query += " AND is_free = 1"
            
        if sort_by_score:
            # Sort by combined score (Heuristic + AI)
            query += """ ORDER BY (
                ((COALESCE(native_tool_score,0) + COALESCE(context_score,0))/1.2 * 0.3) + 
                ((COALESCE(tool_use_score,0) + COALESCE(reasoning_score,0)) * 0.7)
            ) DESC"""

        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def format_model_choice(m: Dict[str, Any], current_val: Optional[str] = None) -> str:
        """Unified UI formatter for questionary menus and CLI lists."""
        markers = []
        if current_val and m['id'] == current_val:
            markers.append("[CURRENT]")
            
        # Recommendation logic
        is_rec = False
        if float(m.get('tool_use_score') or 0) >= 4.0:
            is_rec = True
        elif float(m.get('native_tool_score') or 0) >= 3.0 and int(m.get('context_length', 0)) >= 128000:
            is_rec = True
            
        if is_rec:
            markers.append("[RECOMMENDED]")
            
        marker_str = " ".join(markers) + " " if markers else ""
            
        # 1. Total Stars (Reasoning + Tool Use) / 2
        r_score = float(m.get('reasoning_score') or 0)
        t_score = float(m.get('tool_use_score') or 0)
        avg = (r_score + t_score) / 2.0
        
        stars = "⭐" * int(round(avg)) if avg >= 0.5 else "🌑"
        
        # 2. Details: Reasoning and Tools
        details = f"🧠:{r_score:.1f} 🛠️:{t_score:.1f}" if (r_score > 0 or t_score > 0) else "Pending..."
        
        # 3. Tool Support Emoji
        tool_status = "✅" if float(m.get('native_tool_score') or 0) >= 3 else "❌"
        
        # 4. Price
        is_free = m.get('is_free') == 1
        p_prompt = float(m.get('pricing_prompt') or 0)
        price_str = "FREE" if is_free else f"${p_prompt*1000000:.2f}/1M"
        
        ctx_kb = int(m.get('context_length', 0)) // 1024
        
        return f"{marker_str}{m['id']:<45} | {price_str:>7} | {ctx_kb:>4}k | {stars:<5} | {details} | {tool_status}"

    def set_rating(self, model_id: str, rating: float):
        """Manually set a model rating."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("UPDATE models SET rating = ? WHERE id = ?", (rating, model_id))
        conn.commit()
        conn.close()
        

class ModelEvaluator:
    """
    Evaluates model capabilities using a 'Judge-LLM' grounded in technical metadata.
    """
    
    def __init__(self, model: Optional[str] = None) -> None:
        """
        Initializes the ModelEvaluator with a specific judge model.
        """
        from python_engine.core.llm_client import LLMClient
        self.llm = LLMClient()
        self.model = model or settings.telemetry_analysis_model

    def evaluate_batch(self, models: List[Dict[str, Any]]) -> None:
        """
        Processes a list of models in batches for AI evaluation.
        """
        batch_size = 8
        total_batches = (len(models) + batch_size - 1) // batch_size
        
        logger.info(f"Evaluating {len(models)} models in {total_batches} batches...")
        
        for i in range(0, len(models), batch_size):
            current_batch_idx = (i // batch_size) + 1
            batch = models[i:i+batch_size]
            
            print(f"[*] Processing batch {current_batch_idx}/{total_batches} ({len(batch)} models)...")
            
            retries = 0
            max_retries = settings.sync_retry_limit
            backoff = 2.0
            
            while retries <= max_retries:
                try:
                    self._process_batch(batch)
                    break # Success
                except Exception as e:
                    retries += 1
                    if retries > max_retries:
                        logger.error(f"AI Grounded Evaluation failed permanently for batch after {max_retries} retries: {e}")
                        break
                    
                    wait = backoff ** retries
                    logger.warning(f"Batch failed (attempt {retries}/{max_retries}). Retrying in {wait}s... Error: {e}")
                    time.sleep(wait)
            
            # Mandatory sleep between batches to avoid 429 on free tier
            time.sleep(1.0)

    def _process_batch(self, batch: List[Dict[str, Any]]):
        """Send a grounded prompt to the Judge-LLM and persist results."""
        prompt = self._build_prompt(batch)
        
        response = self.llm.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            model=self.model,
            interactive=False
        )
        
        if not response or not response.content:
            raise ValueError("Empty response from Judge-LLM")
            
        # Robust JSON array parsing
        content = response.content.strip()
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        start = content.find("[")
        end = content.rfind("]") + 1
        if start != -1 and end != 0:
            content = content[start:end]
            
        results = json.loads(content)
        self._persist_evaluation(results)

    def _build_prompt(self, batch: List[Dict[str, Any]]) -> str:
        # Grounding context: Use technical JSON snippets
        models_context = []
        for m in batch:
            try:
                raw = json.loads(m['raw_json'])
                models_context.append({
                    "id": m['id'],
                    "name": m['name'],
                    "technical_metadata": {
                        "description": m['description'],
                        "supported_parameters": json.loads(m['supported_parameters']),
                        "architecture": raw.get('architecture', {}),
                        "context_length": raw.get('context_length', 0),
                        "top_provider": raw.get('top_provider', {})
                    }
                })
            except:
                models_context.append(m)

        return f"""Du bist ein Strategie-Experte für LLM-Infrastruktur. Analysiere die technischen Profile der folgenden Modelle und bewerte ihre Einsatzfähigkeit.

ANFORDERUNGEN & REGLN:
1. KEINE HALLUZINATIONEN: Deine Bewertung muss ausschließlich auf den beigefügten Fakten ('technical_metadata') basieren.
2. TOOL-USE SCORING (0-5):
   - MUSS: Wenn 'supported_parameters' weder 'tools' noch 'functions' noch 'function_calling' enthält -> Score maximal 1.0.
   - HEURISTIK: Modelle mit nativer Tool-Unterstützung auf Text-Modalität erhalten Basis 3.0.
   - SOTA: Scores > 4.5 nur für etablierte High-End Modelle mit belegter Zuverlässigkeit.
3. REASONING SCORING (0-5):
   - Basierend auf Architektur-Details und Context-Länge.
4. LOKALISIERUNG: Erstelle eine prägnante deutsche 'description_de' und technische 'hints_de' (z.B. Optimale System-Prompts, Limitierungen).
5. FORMAT: Antworte AUSSCHLIESSLICH als ein validierbares JSON-Array von Objekten.

MODELLE FÜR EVALUATION:
{json.dumps(models_context, indent=2)}

FORMAT-BEISPIEL:
[
  {{
    "id": "provider/model",
    "reasoning_score": 4.2,
    "tool_use_score": 4.5,
    "description_de": "Leistungsstarkes Modell für komplexe Agenten-Workflows.",
    "hints_de": "Nutzt JSON-Modus zuverlässig. Ideal für Tool-Calling.",
    "rating": 4.3
  }}
]"""

    def _persist_evaluation(self, results: List[Dict[str, Any]]):
        """Update the database with AI results."""
        conn = sqlite3.connect(settings.models_db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        
        for res in results:
            m_id = res.get('id')
            if not m_id: continue
            
            cursor.execute("""
                UPDATE models SET
                    reasoning_score = ?,
                    tool_use_score = ?,
                    description_de = ?,
                    hints_de = ?,
                    last_evaluated = ?
                WHERE id = ?
            """, (
                res.get('reasoning_score', 0),
                res.get('tool_use_score', 0),
                res.get('description_de', ''),
                res.get('hints_de', ''),
                now,
                m_id
            ))
            
        conn.commit()
        conn.close()

