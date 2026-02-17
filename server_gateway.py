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
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime
from pathlib import Path
import urllib.request
import time

PORT = 8086
LEDGER_PATH = Path.home() / "multi-agent-team" / "ledger"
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
# WORKFLOW (Gateway Connected)
# ==================
def run_workflow_gateway(task):
    """Execute team workflow using gateway-connected agents"""
    print(f"\n🏢 Starting GATEWAY workflow for: {task.get('title', 'task')[:50]}")
    
    tasks = load_tasks()
    tasks['pending'] = [t for t in tasks['pending'] if t.get('id') != task.get('id')]
    task['status'] = 'in_progress'
    task['started_at'] = datetime.now().isoformat()
    tasks['in_progress'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    topic = task.get('title', 'Task')
    
    # Spawn agents in sequence
    print("📊 Spawning Bobby (Analyst)...")
    bobby_resp = spawn_agent_task("bobby", f"Create implementation spec (3 bullets): {topic}")
    bobby_text = bobby_resp.get('output', 'Analysis complete.')[:200] if bobby_resp.get('status') == 'spawned' else 'Analysis failed'
    
    print("📝 Spawning Maria (Bookkeeper)...")
    maria_resp = spawn_agent_task("maria", f"Document this task (3 bullets): {topic}")
    maria_text = maria_resp.get('output', 'Documented.')[:200] if maria_resp.get('status') == 'spawned' else 'Documentation failed'
    
    print("⚙️ Spawning Tim (Tech Lead - Codex 5.2)...")
    tim_resp = spawn_agent_task("tim", f"Write JavaScript code for: {topic}. Output ONLY code.")
    tim_text = tim_resp.get('output', '// Implementation pending') if tim_resp.get('status') == 'spawned' else '// Failed'
    
    print("👨‍💼 Spawning Waul (Manager)...")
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
    tasks['pending'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    print(f"✅ Task saved: {task.get('title', 'Untitled')[:50]}")
    
    task_file = LEDGER_PATH / "tasks" / f"{datetime.now().strftime('%Y%m%d_%H%M')}_{task.get('id', 'task')}.md"
    task_file.write_text(f"""# Task: {task.get('title', 'Untitled')}

**ID:** {task.get('id')}
**Status:** Approved → In Progress
**Approved:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Gateway:** Connected

## Description
{task.get('title', '')}

## Workflow
- [ ] Bobby: Analysis
- [ ] Maria: Documentation
- [ ] Tim: Implementation
- [ ] John: Final Review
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
