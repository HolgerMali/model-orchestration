"""
PURPOSE: Manages the jobs.db for tracking session lifecycle, PIDs, and heartbeats.
CONTEXT: Valis Core Engine / Process Layer.
COMPONENTS: JobManager.
PHASE: Phase 6 (Task Management)
"""
import sqlite3
import os
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from python_engine.core.config import settings

logger = logging.getLogger(__name__)

class JobManager:
    """
    Tracks agent jobs in a local SQLite database.
    Ensures DSGVO compliance by keeping all data local and providing cleanup methods.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or str(settings.jobs_db_path)
        self._init_db()

    def _init_db(self):
        """Initializes the jobs database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                session_id TEXT PRIMARY KEY,
                pid INTEGER,
                status TEXT, -- PENDING, RUNNING, COMPLETED, FAILED, CRASHED, PAUSED
                prompt TEXT,
                model TEXT,
                start_time TEXT,
                end_time TEXT,
                last_heartbeat TEXT,
                error_message TEXT
            )
        """)
        conn.commit()
        conn.close()

    def register_job(self, session_id: str, prompt: str, model: str):
        """Registers a new job in the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        pid = os.getpid()
        cursor.execute("""
            INSERT INTO jobs (session_id, pid, status, prompt, model, start_time, last_heartbeat)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                pid=excluded.pid,
                status=excluded.status,
                last_heartbeat=excluded.last_heartbeat
        """, (session_id, pid, "RUNNING", prompt, model, now, now))
        conn.commit()
        conn.close()
        logger.debug(f"Job registered: {session_id} (PID: {pid})")

    def update_status(self, session_id: str, status: str, error: Optional[str] = None):
        """Updates the status of a job."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        if status in ["COMPLETED", "FAILED", "CRASHED"]:
            cursor.execute("""
                UPDATE jobs SET status = ?, end_time = ?, error_message = ?, last_heartbeat = ?
                WHERE session_id = ?
            """, (status, now, error, now, session_id))
        else:
            cursor.execute("""
                UPDATE jobs SET status = ?, last_heartbeat = ?
                WHERE session_id = ?
            """, (status, now, session_id))
        conn.commit()
        conn.close()

    def get_jobs(self, status: Optional[str] = None, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves jobs from the database, optionally filtered by status or session_id."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = "SELECT * FROM jobs"
        params = []
        
        if status or session_id:
            query += " WHERE"
            if status:
                query += " status = ?"
                params.append(status)
            if session_id:
                if status: query += " AND"
                query += " session_id = ?"
                params.append(session_id)
        
        query += " ORDER BY start_time DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def heartbeat(self, session_id: str):
        """Updates the last_heartbeat timestamp for a running job."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        cursor.execute("UPDATE jobs SET last_heartbeat = ? WHERE session_id = ?", (now, session_id))
        conn.commit()
        conn.close()

    def cleanup_crashed_jobs(self):
        """
        Scans for jobs marked as RUNNING but whose PID is no longer active
        or whose heartbeat is stale (> 60s).
        """
        import psutil
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM jobs WHERE status = 'RUNNING'")
        running_jobs = cursor.fetchall()
        
        now = datetime.now()
        for job in running_jobs:
            pid = job['pid']
            session_id = job['session_id']
            last_hb = datetime.fromisoformat(job['last_heartbeat'])
            
            is_alive = False
            try:
                process = psutil.Process(pid)
                if process.is_running():
                    is_alive = True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                is_alive = False
            
            # Check for stale heartbeat (60 seconds)
            stale = (now - last_hb).total_seconds() > 60
            
            if not is_alive or stale:
                logger.warning(f"Detected crashed job: {session_id} (PID {pid}). Marking as CRASHED.")
                self.update_status(session_id, "CRASHED", error="Process terminated unexpectedly or stale heartbeat.")
        
        conn.close()
