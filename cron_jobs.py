#!/usr/bin/env python3
"""
Cron Jobs Database Module for LeanOps Dashboard
Handles SQLite operations, sync with OpenClaw, and API helpers
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any
import subprocess
import time

# Database path
DB_PATH = Path.home() / "multi-agent-team" / "leanops-cache-manager" / "cron_jobs.db"

def init_db():
    """Initialize database with schema"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    # Create tables
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS cron_jobs (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            schedule_expr TEXT NOT NULL,
            schedule_human TEXT,
            enabled BOOLEAN DEFAULT 1,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            payload_type TEXT,
            delivery_channel TEXT,
            delivery_target TEXT,
            timeout_seconds INTEGER DEFAULT 60,
            description TEXT
        );
        
        CREATE TABLE IF NOT EXISTS cron_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL,
            scheduled_for INTEGER,
            started_at INTEGER NOT NULL,
            finished_at INTEGER,
            status TEXT NOT NULL,
            duration_ms INTEGER,
            error_code TEXT,
            error_message TEXT,
            output TEXT,
            deliveries_attempted INTEGER DEFAULT 0,
            deliveries_failed INTEGER DEFAULT 0,
            run_id TEXT UNIQUE,
            FOREIGN KEY (job_id) REFERENCES cron_jobs(id) ON DELETE CASCADE
        );
        
        CREATE INDEX IF NOT EXISTS idx_runs_job_id ON cron_runs(job_id);
        CREATE INDEX IF NOT EXISTS idx_runs_status ON cron_runs(status);
        CREATE INDEX IF NOT EXISTS idx_runs_started_at ON cron_runs(started_at);
        CREATE INDEX IF NOT EXISTS idx_jobs_agent ON cron_jobs(agent_id);
    ''')
    
    # Seed initial jobs if empty
    cursor = conn.execute("SELECT COUNT(*) FROM cron_jobs")
    if cursor.fetchone()[0] == 0:
        seed_jobs(conn)
    
    conn.commit()
    conn.close()
    print(f"✅ Cron DB initialized at {DB_PATH}")

def seed_jobs(conn: sqlite3.Connection):
    """Seed the 9 existing jobs"""
    now = int(time.time())
    jobs = [
        ('bd3960e4-d80a-4dce-8377-49d8976ed2c3', 'Feature Briefing - 4:00 AM', 'tim', '0 4 * * *', 'Daily at 4:00 AM ET', 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
        ('d365d265-effd-4806-94e1-2377c3696987', 'Feature Briefing - 8:00 AM', 'tim', '0 8 * * *', 'Daily at 8:00 AM ET', 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
        ('8c842c05-833a-4851-a1ce-665d29d7921e', 'Feature Briefing - 12:00 PM', 'tim', '0 12 * * *', 'Daily at 12:00 PM ET', 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
        ('602c2031-47c6-4a24-b950-9b2894585c5', 'Feature Briefing - 4:00 PM', 'tim', '0 16 * * *', 'Daily at 4:00 PM ET', 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
        ('51481b14-639e-431e-87a2-4c77423bd7a2', 'Feature Briefing - 8:00 PM', 'tim', '0 20 * * *', 'Daily at 8:00 PM ET', 'agentTurn', 'imessage', '+16462499616', 300, 'Reddit research for memory/API efficiency features'),
        ('7adf0aba-2f75-4c16-b2e6-abcdeed5730b', 'Feature Briefing - 12:00 AM', 'tim', '0 0 * * *', 'Daily at 12:00 AM ET', 'agentTurn', 'imessage', '+16462499616', 300, 'Reddit research for memory/API efficiency features'),
        ('8a80573b-76e1-4e26-9a0f-84ecd78ddf35', 'Halftime Brief - 9:00 AM', 'waul', '0 9 * * *', 'Daily at 9:00 AM ET', 'agentTurn', 'imessage', '+16462499616', 300, '12-hour summary with ClawCache cost report'),
        ('ab200b28-1dfc-4883-8d99-9214c7e5515f', 'Halftime Brief - 9:00 PM', 'waul', '0 21 * * *', 'Daily at 9:00 PM ET', 'agentTurn', 'imessage', '+16462499616', 300, '12-hour summary with ClawCache cost report'),
        ('69973da6-b71d-4c50-a4df-07fe64487f6d', 'Tim Model Check', 'tim', '*/30 * * * *', 'Every 30 minutes', 'agentTurn', 'none', None, 60, 'Verify Tim is running on correct Codex 5.2 model'),
    ]
    
    conn.executemany('''
        INSERT OR IGNORE INTO cron_jobs 
        (id, name, agent_id, schedule_expr, schedule_human, created_at, updated_at, payload_type, delivery_channel, delivery_target, timeout_seconds, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', [(j[0], j[1], j[2], j[3], j[4], now, now, j[5], j[6], j[7], j[8], j[9]) for j in jobs])

def get_db():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ============ JOB OPERATIONS ============

def list_jobs(filters: Optional[Dict] = None) -> List[Dict]:
    """Get all jobs with current status"""
    conn = get_db()
    
    query = '''
        SELECT 
            j.*,
            r.status as last_status,
            r.started_at as last_run_at,
            r.finished_at as last_finished_at,
            r.duration_ms as last_duration,
            r.error_message as last_error,
            r.deliveries_attempted,
            r.deliveries_failed,
            (SELECT COUNT(*) FROM cron_runs WHERE job_id = j.id AND status != 'pending') as total_runs,
            (SELECT COUNT(*) FROM cron_runs WHERE job_id = j.id AND status = 'error') as error_count
        FROM cron_jobs j
        LEFT JOIN (
            SELECT job_id, MAX(started_at) as max_started
            FROM cron_runs
            WHERE status != 'pending'
            GROUP BY job_id
        ) latest ON j.id = latest.job_id
        LEFT JOIN cron_runs r ON r.job_id = latest.job_id AND r.started_at = latest.max_started
        ORDER BY j.agent_id, j.schedule_expr
    '''
    
    cursor = conn.execute(query)
    jobs = [dict(row) for row in cursor.fetchall()]
    
    # Add computed status
    now = int(time.time())
    for job in jobs:
        job['health_status'] = compute_health_status(job)
        job['next_run_at'] = calculate_next_run(job['schedule_expr'], job['last_run_at'] or now)
        job['last_run_formatted'] = format_timestamp(job['last_run_at'])
        job['next_run_formatted'] = format_timestamp(job['next_run_at'])
    
    conn.close()
    
    # Apply filters
    if filters:
        if filters.get('agent'):
            jobs = [j for j in jobs if j['agent_id'] == filters['agent']]
        if filters.get('status'):
            jobs = [j for j in jobs if j['health_status'].lower() == filters['status'].lower()]
        if filters.get('search'):
            search = filters['search'].lower()
            jobs = [j for j in jobs if search in j['name'].lower()]
    
    return jobs

def get_job(job_id: str) -> Optional[Dict]:
    """Get single job with full details"""
    conn = get_db()
    cursor = conn.execute("SELECT * FROM cron_jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    job = dict(row)
    conn.close()
    return job

def toggle_job(job_id: str, enabled: bool) -> bool:
    """Enable/disable a job"""
    conn = get_db()
    now = int(time.time())
    cursor = conn.execute(
        "UPDATE cron_jobs SET enabled = ?, updated_at = ? WHERE id = ?",
        (1 if enabled else 0, now, job_id)
    )
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success

def update_job(job_id: str, data: Dict) -> bool:
    """Update job configuration"""
    allowed = ['name', 'schedule_expr', 'schedule_human', 'timeout_seconds', 'description']
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return False
    
    conn = get_db()
    updates['updated_at'] = int(time.time())
    
    set_clause = ', '.join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [job_id]
    
    cursor = conn.execute(f"UPDATE cron_jobs SET {set_clause} WHERE id = ?", values)
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success

# ============ RUN OPERATIONS ============

def list_runs(job_id: Optional[str] = None, limit: int = 20) -> List[Dict]:
    """Get recent runs with optional job filter"""
    conn = get_db()
    
    if job_id:
        cursor = conn.execute('''
            SELECT r.*, j.name as job_name, j.agent_id
            FROM cron_runs r
            JOIN cron_jobs j ON r.job_id = j.id
            WHERE r.job_id = ?
            ORDER BY r.started_at DESC
            LIMIT ?
        ''', (job_id, limit))
    else:
        cursor = conn.execute('''
            SELECT r.*, j.name as job_name, j.agent_id
            FROM cron_runs r
            JOIN cron_jobs j ON r.job_id = j.id
            ORDER BY r.started_at DESC
            LIMIT ?
        ''', (limit,))
    
    runs = []
    for row in cursor.fetchall():
        run = dict(row)
        run['started_formatted'] = format_timestamp(run['started_at'])
        run['finished_formatted'] = format_timestamp(run['finished_at'])
        run['duration_formatted'] = format_duration(run['duration_ms'])
        runs.append(run)
    
    conn.close()
    return runs

def get_run(run_id: int) -> Optional[Dict]:
    """Get single run details"""
    conn = get_db()
    cursor = conn.execute('''
        SELECT r.*, j.name as job_name, j.agent_id
        FROM cron_runs r
        JOIN cron_jobs j ON r.job_id = j.id
        WHERE r.id = ?
    ''', (run_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    run = dict(row)
    run['started_formatted'] = format_timestamp(run['started_at'])
    run['finished_formatted'] = format_timestamp(run['finished_at'])
    conn.close()
    return run

def start_run(job_id: str, scheduled_for: Optional[int] = None) -> int:
    """Record a new run starting"""
    conn = get_db()
    now = int(time.time())
    cursor = conn.execute('''
        INSERT INTO cron_runs (job_id, scheduled_for, started_at, status)
        VALUES (?, ?, ?, 'running')
    ''', (job_id, scheduled_for or now, now))
    run_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return run_id

def finish_run(run_id: int, status: str, output: Optional[str] = None, 
               error_code: Optional[str] = None, error_message: Optional[str] = None,
               deliveries_attempted: int = 0, deliveries_failed: int = 0):
    """Update run with completion status"""
    conn = get_db()
    now = int(time.time())
    
    # Get start time to calculate duration
    cursor = conn.execute("SELECT started_at FROM cron_runs WHERE id = ?", (run_id,))
    row = cursor.fetchone()
    duration = (now - row[0]) * 1000 if row else 0
    
    conn.execute('''
        UPDATE cron_runs 
        SET status = ?, finished_at = ?, duration_ms = ?, output = ?,
            error_code = ?, error_message = ?, deliveries_attempted = ?, deliveries_failed = ?
        WHERE id = ?
    ''', (status, now, duration, output, error_code, error_message, 
          deliveries_attempted, deliveries_failed, run_id))
    conn.commit()
    conn.close()

def record_run(job_id: str, status: str, duration_ms: Optional[int] = None,
               error_message: Optional[str] = None, 
               deliveries_attempted: int = 0, deliveries_failed: int = 0) -> int:
    """Record a completed run"""
    conn = get_db()
    now = int(time.time())
    
    cursor = conn.execute('''
        INSERT INTO cron_runs (job_id, started_at, finished_at, status, duration_ms, 
                               error_message, deliveries_attempted, deliveries_failed)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (job_id, now - (duration_ms or 0)//1000 if duration_ms else now, 
          now, status, duration_ms, error_message, deliveries_attempted, deliveries_failed))
    
    run_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return run_id

# ============ SYNC OPERATIONS ============

def sync_from_gateway():
    """Pull current job state from OpenClaw and update our DB"""
    try:
        result = subprocess.run(
            ["openclaw", "cron", "list", "--output", "json"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            return {"error": "Failed to fetch from gateway"}
        
        data = json.loads(result.stdout)
        jobs = data.get("jobs", [])
        
        conn = get_db()
        now = int(time.time())
        
        for job in jobs:
            job_id = job.get("id")
            state = job.get("state", {})
            
            # Update job with latest state info
            conn.execute('''
                UPDATE cron_jobs SET 
                    updated_at = ?,
                    enabled = ?
                WHERE id = ?
            ''', (now, 1 if job.get("enabled", True) else 0, job_id))
            
            # Record run if we don't have this one
            last_run = state.get("lastRunAtMs")
            if last_run:
                last_run_secs = last_run // 1000
                cursor = conn.execute(
                    "SELECT id FROM cron_runs WHERE job_id = ? AND started_at = ?",
                    (job_id, last_run_secs)
                )
                if not cursor.fetchone():
                    status = "error" if state.get("consecutiveErrors", 0) > 0 else "success"
                    duration = state.get("lastDurationMs", 0)
                    error = state.get("lastError")
                    conn.execute('''
                        INSERT INTO cron_runs (job_id, started_at, finished_at, status, duration_ms, error_message)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (job_id, last_run_secs, last_run_secs + duration//1000, 
                          status, duration, error))
        
        conn.commit()
        conn.close()
        return {"synced": len(jobs)}
    except Exception as e:
        return {"error": str(e)}

# ============ HEALTH & STATS ============

def get_health_summary() -> Dict:
    """Get overall health metrics"""
    conn = get_db()
    
    cursor = conn.execute('''
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN enabled = 1 THEN 1 ELSE 0 END) as enabled,
            SUM(CASE WHEN enabled = 0 THEN 1 ELSE 0 END) as disabled
        FROM cron_jobs
    ''')
    jobs = dict(cursor.fetchone())
    
    cursor = conn.execute('''
        SELECT 
            COUNT(*) as total_runs,
            SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) as errors,
            SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successes
        FROM cron_runs
        WHERE started_at > strftime('%s','now') - 86400
    ''')
    runs_24h = dict(cursor.fetchone())
    
    # Count jobs with errors in last 24h
    cursor = conn.execute('''
        SELECT COUNT(DISTINCT job_id) as error_jobs
        FROM cron_runs
        WHERE status = 'error' AND started_at > strftime('%s','now') - 86400
    ''')
    error_jobs = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_jobs": jobs['total'] or 0,
        "enabled_jobs": jobs['enabled'] or 0,
        "disabled_jobs": jobs['disabled'] or 0,
        "jobs_with_errors_24h": error_jobs,
        "runs_24h": runs_24h['total_runs'] or 0,
        "success_24h": runs_24h['successes'] or 0,
        "error_24h": runs_24h['errors'] or 0,
        "updated_at": int(time.time())
    }

# ============ UTILITY FUNCTIONS ============

def compute_health_status(job: Dict) -> str:
    """Compute overall health status for a job"""
    if not job.get('enabled'):
        return 'disabled'
    
    last_status = job.get('last_status')
    error_count = job.get('error_count', 0)
    
    if last_status == 'error':
        return 'error'
    if error_count > 0 and job.get('last_run_at') and (time.time() - job['last_run_at']) < 86400:
        return 'warning'
    if last_status == 'running':
        return 'running'
    return 'healthy'

def calculate_next_run(cron_expr: str, last_run: int) -> int:
    """Calculate next scheduled run time"""
    # This is a simplified calculation - for production use python-crontab
    try:
        from crontab import CronTab
        cron = CronTab(cron_expr)
        return int(cron.next(last_run, default_utc=True))
    except:
        # Fallback: return estimated based on expression
        return last_run + 3600

def format_timestamp(ts: Optional[int]) -> str:
    """Format Unix timestamp to readable string"""
    if not ts:
        return '-'
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

def format_duration(ms: Optional[int]) -> str:
    """Format milliseconds to readable duration"""
    if not ms:
        return '-'
    if ms < 1000:
        return f"{ms}ms"
    if ms < 60000:
        return f"{ms//1000}s"
    return f"{ms//60000}m {(ms%60000)//1000}s"

def get_status_color(status: str) -> str:
    """Get CSS color for status"""
    colors = {
        'healthy': '#00ff88',
        'enabled': '#00ff88',
        'success': '#00ff88',
        'running': '#4ecdc4',
        'warning': '#ff9800',
        'error': '#ff6b6b',
        'disabled': '#666',
        'pending': '#888'
    }
    return colors.get(status.lower(), '#888')

# Initialize on import
if __name__ == "__main__":
    init_db()
    print(json.dumps(list_jobs(), indent=2, default=str))
