#!/usr/bin/env python3
"""
LeanOps Backend Server — Gateway Connected
- Connects live to OpenClaw gateway
- Spawns agent sessions instead of direct API calls
- Reads config from openclaw.json
- Receives approved tasks from UI
- Orchestrates team workflow via gateway
"""

import json
import os
import subprocess
import threading
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime
from pathlib import Path
import urllib.request
import time

PORT = 8086
LEDGER_PATH = Path.home() / "multi-agent-team" / "ledger"

# Initialize Cron DB on startup
try:
    sys.path.insert(0, str(Path.home() / "multi-agent-team"))
    from cron_jobs import init_db, list_jobs, get_job, list_runs, toggle_job, record_run, get_health_summary
    init_db()
    print("✅ Cron jobs database initialized")
except ImportError as e:
    print(f"⚠️ Cron jobs module not loaded: {e}")
    def list_jobs(*args, **kwargs): return []
    def get_job(*args, **kwargs): return None
    def list_runs(*args, **kwargs): return []
    def toggle_job(*args, **kwargs): return False
    def get_health_summary(*args, **kwargs): return {}
TASKS_FILE = LEDGER_PATH / "tasks" / "pending.json"
APPROVALS_FILE = LEDGER_PATH / "tasks" / "approvals.json"
PROJECTS_FILE = LEDGER_PATH / "projects.json"
OFFICE_PATH = Path.home() / "multi-agent-team" / "office"
OBSIDIAN_PATH = Path("/Users/jarvis/Desktop/Openclaw Vault")
OPENCLAW_CONFIG = Path.home() / ".openclaw" / "openclaw.json"
GATEWAY_URL = "ws://127.0.0.1:18789"
GATEWAY_API = "http://127.0.0.1:18789"

# Load gateway config
def load_gateway_config():
    """Load current OpenClaw config"""
    try:
        if OPENCLAW_CONFIG.exists():
            return json.loads(OPENCLAW_CONFIG.read_text())
    except Exception as e:
        print(f"⚠️ Could not load gateway config: {e}")
    return {}

# Get agent model from config
def get_agent_model(agent_id):
    """Get model for agent from gateway config"""
    config = load_gateway_config()
    agents = config.get("agents", {}).get("list", [])
    for agent in agents:
        if agent.get("id") == agent_id:
            return agent.get("model", {}).get("primary", "ollama/llama3.2")
    # Defaults
    defaults = {
        "tim": "openrouter/openai/gpt-5.2-codex",
        "waul": "ollama/kimi-k2.5:cloud",
        "bobby": "ollama/llama3.2",
        "maria": "ollama/llama3.2",
    }
    return defaults.get(agent_id, "ollama/llama3.2")

# Ensure directories exist
(LEDGER_PATH / "tasks").mkdir(parents=True, exist_ok=True)

class LeanOpsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(OFFICE_PATH), **kwargs)
    
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def do_GET(self):
        # Live gateway status
        if self.path == '/api/gateway/status':
            return self.send_json(gateway_status())
        
        # Live agent status
        if self.path == '/api/agents/status':
            return self.send_json(agents_status())
        
        # Tasks API
        if self.path == '/api/tasks':
            return self.send_json(load_tasks())
        
        # Approvals API
        if self.path == '/approvals':
            return self.send_json(load_approvals())
        
        # Projects API
        if self.path == '/projects':
            return self.send_json(load_projects())
        
        # Previews API
        if self.path == '/previews':
            return self.send_json(load_previews())
        
        # Cron Jobs Dashboard API
        if self.path == '/api/cron/jobs':
            import urllib.parse
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            filters = {k: v[0] for k, v in params.items() if v[0]}
            jobs = list_jobs(filters)
            summary = get_health_summary()
            return self.send_json({
                "jobs": jobs,
                "summary": summary,
                "count": len(jobs)
            })
        
        # Cron job runs
        if self.path.startswith('/api/cron/jobs/') and '/runs' in self.path:
            job_id = self.path.split('/')[4]
            runs = list_runs(job_id, limit=20)
            return self.send_json({"runs": runs})
        
        # Single job detail
        if self.path.startswith('/api/cron/jobs/'):
            job_id = self.path.split('/')[-1]
            job = get_job(job_id)
            if job:
                return self.send_json({"job": job})
            return self.send_json({"error": "Job not found"}, 404)
        
        # Health check
        if self.path == '/health':
            return self.send_json({
                "status": "ok",
                "time": datetime.now().isoformat(),
                "gateway_connected": check_gateway(),
                "config_loaded": OPENCLAW_CONFIG.exists()
            })
        
        return super().do_GET()
    
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length) if content_length > 0 else b'{}'
        data = json.loads(post_data) if post_data else {}
        
        # Approve task from CEO
        if self.path == '/api/approve':
            save_task(data)
            threading.Thread(target=run_workflow_gateway, args=(data,)).start()
            return self.send_json({"status": "received", "task_id": data.get('id')})
        
        # Approve pending item (CEO dashboard)
        if self.path == '/approvals/approve':
            result = approve_item(data.get('id'))
            return self.send_json(result)
        
        # Deny pending item
        if self.path == '/approvals/deny':
            result = deny_item(data.get('id'), data.get('reason', ''))
            return self.send_json(result)
        
        # Submit to preview (from employees)
        if self.path == '/preview/submit':
            result = submit_preview(data)
            return self.send_json(result)
        
        # Write to Obsidian
        if self.path == '/obsidian/write':
            result = write_to_obsidian(data)
            return self.send_json(result)
        
        # Spawn agent task (gateway connected)
        if self.path == '/api/agent/spawn':
            result = spawn_agent_task(data.get('agent'), data.get('task'))
            return self.send_json(result)
        
        # Cron Jobs API - POST actions
        if self.path.startswith('/api/cron/jobs/'):
            import re
            match = re.match(r'/api/cron/jobs/([^/]+)', self.path)
            if match:
                job_id = match.group(1)
                if '/retry' in self.path:
                    try:
                        result = subprocess.run(
                            ["openclaw", "cron", "run", "--id", job_id],
                            capture_output=True, text=True, timeout=60
                        )
                        if result.returncode == 0:
                            return self.send_json({"success": True, "job_id": job_id})
                        return self.send_json({"success": False, "error": result.stderr}, 500)
                    except Exception as e:
                        return self.send_json({"success": False, "error": str(e)}, 500)
                if '/toggle' in self.path:
                    try:
                        # Get current state from body or toggle
                        toggle = subprocess.run(
                            ["openclaw", "cron", "list"],
                            capture_output=True, text=True, timeout=30
                        )
                        if toggle.returncode == 0:
                            import json
                            cron_data = json.loads(toggle.stdout)
                            for job in cron_data.get('jobs', []):
                                if job.get('id') == job_id:
                                    enabled = data.get('enabled', not job.get('enabled', True))
                                    subprocess.run(
                                        ["openclaw", "cron", "update", "--id", job_id, "--enabled", str(enabled).lower()],
                                        capture_output=True, text=True, timeout=10
                                    )
                                    return self.send_json({"success": True, "job_id": job_id, "enabled": enabled})
                        return self.send_json({"success": False, "error": "Job not found"}, 404)
                    except Exception as e:
                        return self.send_json({"success": False, "error": str(e)}, 500)
            if match:
                job_id = match.group(1)
                if '/runs' in self.path:
                    runs = list_runs(job_id, limit=20)
                    return self.send_json({"runs": runs})
                else:
                    job = get_job(job_id)
                    if job:
                        return self.send_json({"job": job})
                    return self.send_json({"error": "Job not found"}, 404)
        
        # Cron Jobs Dashboard API
        if self.path == '/api/cron/jobs':
            import urllib.parse, re
            parsed = urllib.parse.urlparse(self.path)
            params = urllib.parse.parse_qs(parsed.query)
            filters = {
                'agent': params.get('agent', [''])[0],
                'status': params.get('status', [''])[0],
                'search': params.get('search', [''])[0]
            }
            filters = {k: v for k, v in filters.items() if v}
            jobs = list_jobs(filters)
            summary = get_health_summary()
            return self.send_json({
                "jobs": jobs,
                "summary": summary,
                "count": len(jobs)
            })
        
        if self.path.startswith('/api/cron/jobs/'):
            match = re.match(r'/api/cron/jobs/([^/]+)', self.path)
            if match:
                job_id = match.group(1)
                runs_match = re.search(r'/runs/?$', self.path)
                if runs_match:
                    runs = list_runs(job_id, limit=20)
                    return self.send_json({"runs": runs})
                else:
                    job = get_job(job_id)
                    if job:
                        return self.send_json({"job": job})
                    return self.send_json({"error": "Job not found"}, 404)
        
        # Cron job actions (POST endpoints)
        if self.path.startswith('/api/cron/jobs/'):
            path_parts = self.path.split('/')
            if len(path_parts) >= 5:
                job_id = path_parts[4]
                if self.path.endswith('/retry'):
                    result = retry_cron_job(job_id)
                    return self.send_json(result)
                elif self.path.endswith('/toggle'):
                    result = toggle_cron_job(job_id, data.get('enabled', True))
                    return self.send_json(result)
                elif self.path.endswith('/runs'):
                    return self.send_json(get_cron_job_runs(job_id))
                else:
                    return self.send_json(get_cron_job_detail(job_id))
        
        # Monitoring endpoints
        if self.path == '/api/monitoring/cron':
            return self.send_json(get_cron_status())
        
        if self.path == '/api/monitoring/cache':
            return self.send_json(get_cache_status())
        
        if self.path == '/api/monitoring/tokens':
            return self.send_json(get_token_usage())
        
        if self.path == '/api/monitoring/jobs':
            return self.send_json(get_live_jobs())
        
        if self.path == '/api/monitoring/all':
            return self.send_json({
                "cron": get_cron_status(),
                "cache": get_cache_status(),
                "tokens": get_token_usage(),
                "jobs": get_live_jobs(),
                "timestamp": datetime.now().isoformat()
            })
        
        self.send_response(404)
        self.end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")


# ==================
# GATEWAY INTEGRATION
# ==================
def check_gateway():
    """Check if OpenClaw gateway is reachable"""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(('127.0.0.1', 18789))
        sock.close()
        return result == 0
    except:
        return False


def gateway_status():
    """Get current gateway status"""
    config = load_gateway_config()
    return {
        "reachable": check_gateway(),
        "url": GATEWAY_URL,
        "agents_configured": len(config.get("agents", {}).get("list", [])),
        "default_model": config.get("agents", {}).get("defaults", {}).get("model", {}).get("primary", "unknown")
    }


def agents_status():
    """Get agent statuses from config"""
    config = load_gateway_config()
    agents = config.get("agents", {}).get("list", [])
    return {
        "agents": [
            {
                "id": a.get("id"),
                "model": a.get("model", {}).get("primary"),
                "status": "configured"
            }
            for a in agents
        ]
    }


# ==================
# AGENT SPAWNING (Gateway Connected)
# ==================
def spawn_agent_task(agent_id, task_description):
    """Spawn an agent task via OpenClaw gateway"""
    model = get_agent_model(agent_id)
    
    # Build task message
    messages = {
        "tim": f"You are Tim, Tech Lead. Write clean JavaScript code for: {task_description}\n\nOutput ONLY the code, no explanation.",
        "bobby": f"You are Bobby, Analyst. Analyze this request and provide 3 concrete implementation bullets: {task_description}",
        "maria": f"You are Maria, Bookkeeper. Document this task with 3 key points for the Ledger: {task_description}",
        "waul": f"You are Waul, Manager. Review this work and give a brief quality assessment (2 bullets) and verdict PASS or NEEDS_WORK: {task_description}"
    }
    
    task_msg = messages.get(agent_id, f"Task: {task_description}")
    
    # Call openclaw CLI to spawn
    try:
        import subprocess
        result = subprocess.run(
            ["openclaw", "sessions", "spawn", 
             "--agent", agent_id,
             "--message", task_msg,
             "--timeout", "120"],
            capture_output=True,
            text=True,
            timeout=130
        )
        
        if result.returncode == 0:
            return {
                "status": "spawned",
                "agent": agent_id,
                "model": model,
                "output": result.stdout[-500:] if len(result.stdout) > 500 else result.stdout
            }
        else:
            return {
                "status": "error",
                "error": result.stderr,
                "agent": agent_id
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "agent": agent_id
        }


# ==================
# MONITORING DASHBOARD
# ==================
def get_cron_status():
    """Get live cron job status from gateway"""
    try:
        import subprocess
        result = subprocess.run(
            ["openclaw", "cron", "list"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        return {"error": "Could not fetch cron jobs"}
    except Exception as e:
        return {"error": str(e)}


# ==================
# CRON JOBS DASHBOARD API
# ==================
def get_cron_jobs_dashboard(filters=None):
    """Get cron jobs with dashboard-enriched data"""
    try:
        # Import and initialize cron_jobs module
        import sys
        sys.path.insert(0, str(Path.home() / "multi-agent-team"))
        import cron_jobs
        cron_jobs.init_db()
        
        # Sync with gateway first
        cron_jobs.sync_from_gateway()
        
        # Get jobs with filters
        jobs = cron_jobs.list_jobs(filters)
        summary = cron_jobs.get_health_summary()
        
        return {
            "jobs": jobs,
            "summary": summary,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"error": str(e), "jobs": [], "summary": {}}


def get_cron_job_detail(job_id):
    """Get detailed info for a single job"""
    try:
        import sys
        sys.path.insert(0, str(Path.home() / "multi-agent-team"))
        import cron_jobs
        
        job = cron_jobs.get_job(job_id)
        if not job:
            return {"error": "Job not found"}
        
        # Add current health status
        jobs = cron_jobs.list_jobs()
        job_with_status = next((j for j in jobs if j['id'] == job_id), job)
        
        return {"job": job_with_status}
    except Exception as e:
        return {"error": str(e)}


def get_cron_job_runs(job_id, limit=20):
    """Get run history for a job"""
    try:
        import sys
        sys.path.insert(0, str(Path.home() / "multi-agent-team"))
        import cron_jobs
        
        runs = cron_jobs.list_runs(job_id=job_id, limit=limit)
        return {"runs": runs}
    except Exception as e:
        return {"error": str(e), "runs": []}


def retry_cron_job(job_id):
    """Trigger a cron job to run immediately"""
    try:
        import subprocess
        result = subprocess.run(
            ["openclaw", "cron", "run", job_id],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return {"success": True, "message": "Job triggered"}
        else:
            return {"success": False, "error": result.stderr or "Failed to trigger job"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def toggle_cron_job(job_id, enabled):
    """Enable/disable a cron job via gateway"""
    try:
        import subprocess
        action = "enable" if enabled else "disable"
        result = subprocess.run(
            ["openclaw", "cron", action, job_id],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            # Update local DB
            import sys
            sys.path.insert(0, str(Path.home() / "multi-agent-team"))
            import cron_jobs
            cron_jobs.toggle_job(job_id, enabled)
            return {"success": True, "message": f"Job {action}d"}
        else:
            return {"success": False, "error": result.stderr or f"Failed to {action} job"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_cache_status():
    """Get ClawCache status"""
    try:
        cache_db = Path.home() / "multi-agent-team" / "leanops-cache-manager" / "leancache.db"
        if not cache_db.exists():
            return {"status": "not_initialized", "message": "No cache database found"}
        
        import sqlite3
        conn = sqlite3.connect(str(cache_db))
        cursor = conn.cursor()
        
        # Get basic stats
        cursor.execute("SELECT COUNT(*) FROM cache")
        total_entries = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*), SUM(hits) FROM cache WHERE hits > 0")
        hit_data = cursor.fetchone()
        active_entries = hit_data[0] or 0
        total_hits = hit_data[1] or 0
        
        # Get model breakdown
        cursor.execute("SELECT model, COUNT(*), SUM(hits) FROM cache GROUP BY model")
        model_stats = []
        for row in cursor.fetchall():
            if row[0]:  # model name
                model_stats.append({
                    "model": row[0],
                    "entries": row[1],
                    "hits": row[2] or 0
                })
        
        conn.close()
        
        return {
            "status": "active",
            "total_entries": total_entries,
            "active_entries": active_entries,
            "total_hits": total_hits,
            "hit_rate": round(total_hits / total_entries * 100, 1) if total_entries > 0 else 0,
            "models": model_stats,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def get_token_usage():
    """Get token usage from LeanCache tracking"""
    try:
        # Try to get from LeanCache tracker
        tracker_file = Path.home() / "multi-agent-team" / "leanops-cache-manager" / "tracker.json"
        if tracker_file.exists():
            data = json.loads(tracker_file.read_text())
            return {
                "status": "active",
                "total_calls": data.get("total_calls", 0),
                "total_tokens": data.get("total_tokens", 0),
                "estimated_cost": data.get("estimated_cost", 0.0),
                "by_model": data.get("by_model", {}),
                "timestamp": datetime.now().isoformat()
            }
        
        # Fallback from LeanCache report
        import subprocess
        result = subprocess.run(
            ["python3", "-m", "leancache", "report", "--days", "1"],
            cwd=str(Path.home() / "multi-agent-team" / "leanops-cache-manager"),
            capture_output=True,
            text=True,
            timeout=10
        )
        
        # Parse text output
        output = result.stdout if result.returncode == 0 else ""
        
        return {
            "status": "active",
            "report_available": result.returncode == 0,
            "raw_output": output[:500],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


def get_live_jobs():
    """Get current Belt OS jobs"""
    try:
        tasks = load_tasks()
        return {
            "status": "active",
            "pending": len(tasks.get("pending", [])),
            "in_progress": len(tasks.get("in_progress", [])),
            "review": len(tasks.get("review", [])),
            "completed": len(tasks.get("completed", [])),
            "pending_tasks": tasks.get("pending", []),
            "in_progress_tasks": tasks.get("in_progress", []),
            "review_tasks": tasks.get("review", []),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ==================
# iMessage NOTIFICATION
# ==================
def send_imessage_notification(task, bobby_text, maria_text, waul_text):
    """Send iMessage to CEO after Waul reviews"""
    try:
        import subprocess
        
        topic = task.get('title', 'Task')
        task_id = task.get('id', 'unknown')
        
        # Build message
        verdict = "✅ PASS" if "PASS" in str(waul_text).upper() else "⚠️ NEEDS_WORK" if "NEEDS_WORK" in str(waul_text).upper() else "🔄 PENDING"
        
        message = f"""🏢 BELT OS — Task Complete

📋 Task: {topic[:60]}{'...' if len(topic) > 60 else ''}
🆔 ID: {task_id[:20]}

👥 TEAM WORK:
📊 Bobby: {str(bobby_text)[:80]}{'...' if len(str(bobby_text)) > 80 else ''}
📝 Maria: {str(maria_text)[:80]}{'...' if len(str(maria_text)) > 80 else ''}
⚙️ Tim: Coded (see implementations/)

👨‍💼 WAUL REVIEW:
{verdict}
{str(waul_text)[:150]}{'...' if len(str(waul_text)) > 150 else ''}

📁 Code: implementations/feature_{task_id}.js
✏️ Approve/Deny at: http://localhost:8086/approvals"""
        
        # Send via imsg CLI
        subprocess.run(
            ["imsg", "send", "+16462499616", message],
            capture_output=True,
            timeout=30
        )
        print(f"📱 iMessage sent to CEO: {topic[:30]}...")
        
    except Exception as e:
        print(f"⚠️ Could not send iMessage: {e}")


# ==================
# WORKFLOW (Gateway Connected)
# ==================
def run_workflow_gateway(task):
    """Execute team workflow using gateway-connected agents
    
    CODING LOCK: Tim is the ONLY agent who writes code.
    - Bobby: Analysis only (no code)
    - Maria: Documentation only (no code)  
    - Waul: Review only (no code)
    - Tim: ALL implementation code (Codex 5.2)
    """
    print(f"\n🏢 Starting GATEWAY workflow for: {task.get('title', 'task')[:50]}")
    print("🔒 CODING POLICY: Tim codes everything. No other agent writes code.")
    
    tasks = load_tasks()
    tasks['pending'] = [t for t in tasks['pending'] if t.get('id') != task.get('id')]
    task['status'] = 'in_progress'
    task['started_at'] = datetime.now().isoformat()
    task['coder'] = 'tim'  # LOCKED: Tim is the coder
    tasks['in_progress'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    topic = task.get('title', 'Task')
    
    # Spawn agents in sequence - ONLY Tim codes
    print("📊 Spawning Bobby (Analyst - NO CODE)...")
    bobby_resp = spawn_agent_task("bobby", f"Create implementation spec (3 bullets): {topic}\n\nIMPORTANT: Bobby does NOT write code. Only analysis.")
    bobby_text = bobby_resp.get('output', 'Analysis complete.')[:200] if bobby_resp.get('status') == 'spawned' else 'Analysis failed'
    
    print("📝 Spawning Maria (Bookkeeper - NO CODE)...")
    maria_resp = spawn_agent_task("maria", f"Document this task (3 bullets): {topic}\n\nIMPORTANT: Maria does NOT write code. Only documentation.")
    maria_text = maria_resp.get('output', 'Documented.')[:200] if maria_resp.get('status') == 'spawned' else 'Documentation failed'
    
    print("⚙️ Spawning Tim (Tech Lead - THE CODER)...")
    print("   🔒 Tim is writing ALL code. No other agent codes.")
    tim_resp = spawn_agent_task("tim", f"You are the SOLE CODER for LeanOps. Write JavaScript code for: {topic}\n\nCRITICAL: Only YOU write code. Output ONLY the code, no explanation.")
    tim_text = tim_resp.get('output', '// Implementation pending') if tim_resp.get('status') == 'spawned' else '// Failed'
    
    print("👨‍💼 Spawning Waul (Manager - NO CODE)...")
    review_input = f"Team completed: {topic}. Review and say PASS or NEEDS_WORK"
    waul_resp = spawn_agent_task("waul", review_input)
    waul_text = waul_resp.get('output', 'Review pending')[:200] if waul_resp.get('status') == 'spawned' else 'Review failed'
    
    # Save implementation
    impl_file = OFFICE_PATH / "implementations" / f"feature_{task.get('id', 'task')}.js"
    impl_file.parent.mkdir(exist_ok=True)
    impl_file.write_text(f"""// Feature: {topic}
// Implemented: {datetime.now().strftime('%Y-%m-%d %H:%M')}
// Task ID: {task.get('id')}
// Model: {get_agent_model('tim')}
// Gateway: Connected

{tim_text or '// Implementation pending'}
""")
    print(f"   📁 Code written to: {impl_file}")
    
    # Save to Obsidian
    write_to_obsidian({
        "folder": "01_Projects/Active",
        "filename": f"{datetime.now().strftime('%Y-%m-%d')}_{task.get('id', 'task')}.md",
        "content": f"""---
title: "{topic}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
status: "in_review"
owners: ["Tim", "Bobby", "Maria"]
gateway: "connected"
---

## Summary
- {topic}

## Bobby's Analysis
{bobby_text or 'Analysis complete.'}

## Maria's Notes
{maria_text or 'Documented.'}

## Tim's Implementation
**Code file:** `implementations/feature_{task.get('id', 'task')}.js`
**Model:** {get_agent_model('tim')}

## Waul's Review
{waul_text or 'Pending...'}
"""
    })
    
    # Submit to preview
    submit_preview({
        "id": task.get('id'),
        "title": topic,
        "description": bobby_text[:100] if bobby_text else "Implementation complete",
        "author": "Tim",
        "previewUrl": f"http://localhost:8091/implementations/feature_{task.get('id', 'task')}.js"
    })
    
    # Move to review
    tasks = load_tasks()
    tasks['in_progress'] = [t for t in tasks['in_progress'] if t.get('id') != task.get('id')]
    task['status'] = 'review'
    task['work_completed_at'] = datetime.now().isoformat()
    tasks['review'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    # Notify CEO via iMessage
    send_imessage_notification(task, bobby_text, maria_text, waul_text)
    
    print(f"✅ Task ready for CEO approval: {topic[:50]}")


# ==================
# TASKS
# ==================
def load_tasks():
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text())
    return {"pending": [], "in_progress": [], "review": [], "completed": []}


def save_task(task):
    tasks = load_tasks()
    task['approved_at'] = datetime.now().isoformat()
    task['status'] = 'approved'
    task['coder'] = 'tim'  # LOCKED: Tim is the only coder
    task['coding_policy'] = 'Tim only - locked to Codex 5.2'
    tasks['pending'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    print(f"✅ Task saved: {task.get('title', 'Untitled')[:50]}")
    print(f"🔒 CODER LOCKED: Tim (openrouter/openai/gpt-5.2-codex)")
    
    task_file = LEDGER_PATH / "tasks" / f"{datetime.now().strftime('%Y%m%d_%H%M')}_{task.get('id', 'task')}.md"
    task_file.write_text(f"""# Task: {task.get('title', 'Untitled')}

**ID:** {task.get('id')}
**Status:** Approved → In Progress
**Approved:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Gateway:** Connected
**Coder:** 🔒 TIM ONLY (Codex 5.2)

## Description
{task.get('title', '')}

## Workflow (CODING LOCK)
- [ ] Bobby: Analysis (NO CODE)
- [ ] Maria: Documentation (NO CODE)
- [ ] 🔒 Tim: Implementation (SOLO CODER)
- [ ] Waul: Review (NO CODE)
- [ ] John: Final Review

## Policy
**Tim is the ONLY agent who writes code.** All implementation is done by Tim using openrouter/openai/gpt-5.2-codex.
Bobby, Maria, and Waul do NOT write code under any circumstances.
""")


# ==================
# APPROVALS (CEO Dashboard)
# ==================
def load_approvals():
    if APPROVALS_FILE.exists():
        return json.loads(APPROVALS_FILE.read_text())
    return {"pending": [], "approved": [], "denied": []}


def save_approvals(approvals):
    APPROVALS_FILE.write_text(json.dumps(approvals, indent=2))


def approve_item(item_id):
    approvals = load_approvals()
    item = next((a for a in approvals['pending'] if a['id'] == item_id), None)
    if not item:
        return {"status": "error", "message": "Item not found"}
    
    approvals['pending'] = [a for a in approvals['pending'] if a['id'] != item_id]
    item['approved_at'] = datetime.now().isoformat()
    item['status'] = 'approved'
    approvals['approved'].append(item)
    save_approvals(approvals)
    
    projects = load_projects()
    projects['projects'].append({
        "name": item.get('title', 'Untitled'),
        "url": item.get('previewUrl', '').replace('8091', '8090'),
        "status": "live",
        "approved_at": datetime.now().isoformat()
    })
    save_projects(projects)
    
    write_to_obsidian({
        "folder": "02_Decisions/Approved",
        "filename": f"{datetime.now().strftime('%Y-%m-%d')}_{item_id}.md",
        "content": f"""---
title: "{item.get('title', 'Untitled')}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
status: "approved"
owners: ["{item.get('author', 'Team')}"]
gateway: "connected"
---

## Summary
- {item.get('description', 'Approved by CEO')}

## Details
- Approved: {datetime.now().strftime('%Y-%m-%d %H:%M')}
- Author: {item.get('author', 'Team')}
- Production URL: {item.get('previewUrl', '').replace('8091', '8090')}
"""
    })
    
    print(f"✅ Approved: {item.get('title', item_id)}")
    return {"status": "approved", "id": item_id}


def deny_item(item_id, reason=''):
    approvals = load_approvals()
    item = next((a for a in approvals['pending'] if a['id'] == item_id), None)
    if not item:
        return {"status": "error", "message": "Item not found"}
    
    approvals['pending'] = [a for a in approvals['pending'] if a['id'] != item_id]
    item['denied_at'] = datetime.now().isoformat()
    item['deny_reason'] = reason
    item['status'] = 'denied'
    approvals['denied'].append(item)
    save_approvals(approvals)
    
    write_to_obsidian({
        "folder": "02_Decisions/Rejected",
        "filename": f"{datetime.now().strftime('%Y-%m-%d')}_{item_id}.md",
        "content": f"""---
title: "{item.get('title', 'Untitled')}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
status: "rejected"
---

## Summary
- DENIED: {item.get('description', '')}

## Reason
{reason or 'No reason provided'}
"""
    })
    
    print(f"❌ Denied: {item.get('title', item_id)}")
    return {"status": "denied", "id": item_id}


# ==================
# PROJECTS
# ==================
def load_projects():
    if PROJECTS_FILE.exists():
        return json.loads(PROJECTS_FILE.read_text())
    return {"projects": [
        {"name": "QuickInvoice", "url": "http://localhost:8090/invoice", "status": "live"},
        {"name": "WaitlistBoost", "url": "http://localhost:8090/waitlist", "status": "live"}
    ]}


def save_projects(projects):
    PROJECTS_FILE.write_text(json.dumps(projects, indent=2))


# ==================
# PREVIEWS
# ==================
def load_previews():
    approvals = load_approvals()
    return {"previews": [
        {
            "name": a.get('title', 'Untitled'),
            "description": a.get('description', ''),
            "author": a.get('author', 'Team'),
            "url": a.get('previewUrl', '#')
        }
        for a in approvals.get('pending', [])
    ]}


def submit_preview(data):
    """Employee submits work to preview (pending CEO approval)"""
    approvals = load_approvals()
    
    item = {
        "id": data.get('id', f"preview-{datetime.now().strftime('%Y%m%d%H%M%S')}"),
        "title": data.get('title', 'Untitled'),
        "description": data.get('description', ''),
        "author": data.get('author', 'Team'),
        "previewUrl": data.get('previewUrl', f"http://localhost:8091/{data.get('id', 'preview')}"),
        "created": datetime.now().isoformat(),
        "status": "pending"
    }
    
    approvals['pending'].append(item)
    save_approvals(approvals)
    
    print(f"📝 Preview submitted: {item['title']} by {item['author']}")
    return {"status": "submitted", "id": item['id']}


# ==================
# OBSIDIAN INTEGRATION
# ==================
def write_to_obsidian(data):
    """Write note to Obsidian vault"""
    folder = data.get('folder', '')
    filename = data.get('filename', f"{datetime.now().strftime('%Y-%m-%d')}_note.md")
    content = data.get('content', '')
    
    target_dir = OBSIDIAN_PATH / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    
    target_file = target_dir / filename
    target_file.write_text(content)
    
    print(f"📝 Written to Obsidian: {folder}/{filename}")
    return {"status": "written", "path": str(target_file)}


# ==================
# SERVER START
# ==================
if __name__ == '__main__':
    # Check gateway connection
    gateway_connected = check_gateway()
    config = load_gateway_config()
    agents = config.get("agents", {}).get("list", [])
    
    print(f"""
╔════════════════════════════════════════════════════════════════╗
║     🏢 LeanOps Server v3.0 — GATEWAY CONNECTED                 ║
╠════════════════════════════════════════════════════════════════╣
║  UI:        http://localhost:{PORT}                               ║
║  API:       http://localhost:{PORT}/api/                          ║
║  Gateway:   {GATEWAY_URL} ({'✅ UP' if gateway_connected else '❌ DOWN'})
║  Config:    {OPENCLAW_CONFIG} ({'✅ Loaded' if config else '⚠️ Default'})
╠════════════════════════════════════════════════════════════════╣
║  Agents Configured:                                            ║""")
    
    for agent in agents:
        model = agent.get("model", {}).get("primary", "unknown")
        print(f"║    • {agent.get('id', 'unknown'):10} → {model}")
    
    print(f"""╠════════════════════════════════════════════════════════════════╣
║  New Endpoints:                                                ║
║    GET  /api/gateway/status    — Live gateway status           ║
║    GET  /api/agents/status     — Agent configurations          ║
║    POST /api/agent/spawn       — Spawn agent task              ║
╚════════════════════════════════════════════════════════════════╝
""")
    
    if not gateway_connected:
        print("⚠️  WARNING: Gateway not reachable. Falling back to direct API calls.")
    
    server = HTTPServer(('0.0.0.0', PORT), LeanOpsHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
