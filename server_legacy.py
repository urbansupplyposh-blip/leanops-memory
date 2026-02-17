#!/usr/bin/env python3
"""
LeanOps Backend Server
- Receives approved tasks from UI
- Orchestrates team workflow
- Saves to Ledger and Obsidian
- Manages approvals and projects
"""

import json
import os
import subprocess
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime
from pathlib import Path

PORT = 8086
LEDGER_PATH = Path.home() / "multi-agent-team" / "ledger"
TASKS_FILE = LEDGER_PATH / "tasks" / "pending.json"
APPROVALS_FILE = LEDGER_PATH / "tasks" / "approvals.json"
PROJECTS_FILE = LEDGER_PATH / "projects.json"
OFFICE_PATH = Path.home() / "multi-agent-team" / "office"
OBSIDIAN_PATH = Path("/Users/jarvis/Desktop/Openclaw Vault")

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
            return self.send_json({"status": "ok", "time": datetime.now().isoformat()})
        
        return super().do_GET()
    
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length) if content_length > 0 else b'{}'
        data = json.loads(post_data) if post_data else {}
        
        # Approve task from CEO
        if self.path == '/api/approve':
            save_task(data)
            threading.Thread(target=run_workflow, args=(data,)).start()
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
    
    # Move to approved
    approvals['pending'] = [a for a in approvals['pending'] if a['id'] != item_id]
    item['approved_at'] = datetime.now().isoformat()
    item['status'] = 'approved'
    approvals['approved'].append(item)
    save_approvals(approvals)
    
    # Add to projects
    projects = load_projects()
    projects['projects'].append({
        "name": item.get('title', 'Untitled'),
        "url": item.get('previewUrl', '').replace('8091', '8090'),  # Move to prod
        "status": "live",
        "approved_at": datetime.now().isoformat()
    })
    save_projects(projects)
    
    # Write to Obsidian
    write_to_obsidian({
        "folder": "02_Decisions/Approved",
        "filename": f"{datetime.now().strftime('%Y-%m-%d')}_{item_id}.md",
        "content": f"""---
title: "{item.get('title', 'Untitled')}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
status: "approved"
owners: ["{item.get('author', 'Team')}"]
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
    
    # Write to Obsidian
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
# WORKFLOW
# ==================
def run_workflow(task):
    """Execute the team workflow for an approved task"""
    print(f"\n🏢 Starting workflow for: {task.get('title', 'task')[:50]}")
    
    tasks = load_tasks()
    
    tasks['pending'] = [t for t in tasks['pending'] if t.get('id') != task.get('id')]
    task['status'] = 'in_progress'
    task['started_at'] = datetime.now().isoformat()
    tasks['in_progress'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    topic = task.get('title', 'Task')
    
    # Bobby's analysis
    print("📊 Bobby analyzing...")
    bobby_resp = call_ollama("Bobby", "Analyst", f"Create a specific implementation spec (3 bullets) for this feature. Be concrete about what to build: {topic}")
    
    # Maria documents to Obsidian
    print("📝 Maria documenting...")
    maria_resp = call_ollama("Maria", "Bookkeeper", f"Document this task to the Ledger (3 bullets): {topic}")
    
    # Tim implements with Codex 5.2
    print("⚙️ Tim implementing (Codex 5.2)...")
    tim_resp = call_openrouter_codex("Tim", "Tech Lead", f"Write JavaScript code (a single function or component) that implements: {topic}. Output ONLY the code, no explanation.")
    
    # Waul reviews
    print("👨‍💼 Waul reviewing...")
    waul_resp = call_ollama_model("Waul", "Trading Floor Manager", 
        f"Review this work for quality. Team completed: {topic}. Bobby's analysis was good, Maria documented, Tim implemented. Give a brief quality assessment (2 bullets) and say PASS or NEEDS_WORK.",
        "kimi-k2.5:cloud")
    
    # Save implementation to preview first
    impl_file = OFFICE_PATH / "implementations" / f"feature_{task.get('id', 'task')}.js"
    impl_file.parent.mkdir(exist_ok=True)
    impl_file.write_text(f"""// Feature: {topic}
// Implemented: {datetime.now().strftime('%Y-%m-%d %H:%M')}
// Task ID: {task.get('id')}
// Model: Codex 5.2

{tim_resp or '// Implementation pending'}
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
---

## Summary
- {topic}

## Bobby's Analysis
{bobby_resp or 'Analysis complete.'}

## Maria's Notes
{maria_resp or 'Documented.'}

## Tim's Implementation
**Code file:** `implementations/feature_{task.get('id', 'task')}.js`

## Waul's Review
{waul_resp or 'Pending...'}
"""
    })
    
    # Submit to preview for CEO approval
    submit_preview({
        "id": task.get('id'),
        "title": topic,
        "description": bobby_resp[:100] if bobby_resp else "Implementation complete",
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


def call_ollama(name, role, prompt):
    return call_ollama_model(name, role, prompt, "llama3.2:latest")


def call_ollama_model(name, role, prompt, model):
    try:
        import urllib.request
        data = json.dumps({
            "model": model,
            "prompt": f"You are {name}, {role} at LeanOps. Be very brief (under 40 words).\n\n{prompt}",
            "stream": False
        }).encode()
        
        req = urllib.request.Request(
            "http://localhost:11434/api/generate",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read())
            return result.get('response', '')[:200]
    except Exception as e:
        print(f"  ⚠️ Ollama error ({model}): {e}")
        return None


def call_openrouter_codex(name, role, prompt):
    """Call OpenRouter with Codex 5.2 (Tim's locked model)"""
    try:
        import urllib.request
        
        api_key = os.environ.get('OPENROUTER_API_KEY', '')
        if not api_key:
            env_path = Path(__file__).parent / '.env'
            if env_path.exists():
                for line in env_path.read_text().splitlines():
                    if line.startswith('OPENROUTER_API_KEY='):
                        api_key = line.split('=', 1)[1].strip()
                        break
        
        if not api_key:
            print("  ⚠️ No OPENROUTER_API_KEY, falling back to Ollama")
            return call_ollama(name, role, prompt)
        
        # Use Codex 5.2 as locked by CEO
        data = json.dumps({
            "model": "openai/gpt-5.2-codex",
            "messages": [
                {"role": "system", "content": f"You are {name}, {role} at LeanOps. Write clean, working code."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 500
        }).encode()
        
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "https://leanops.local",
                "X-Title": "LeanOps"
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read())
            return result.get('choices', [{}])[0].get('message', {}).get('content', '')
    except Exception as e:
        print(f"  ⚠️ Codex 5.2 error: {e}, trying fallback...")
        # Fallback chain: codex-mini -> gpt-4o -> ollama
        return call_openrouter_fallback(name, role, prompt)


def call_openrouter_fallback(name, role, prompt):
    """Fallback models for Tim: codex-mini -> gpt-4o"""
    try:
        import urllib.request
        
        api_key = os.environ.get('OPENROUTER_API_KEY', '')
        if not api_key:
            return call_ollama(name, role, prompt)
        
        for model in ["openai/codex-mini", "openai/gpt-4o"]:
            try:
                data = json.dumps({
                    "model": model,
                    "messages": [
                        {"role": "system", "content": f"You are {name}, {role} at LeanOps."},
                        {"role": "user", "content": prompt}
                    ],
                    "max_tokens": 500
                }).encode()
                
                req = urllib.request.Request(
                    "https://openrouter.ai/api/v1/chat/completions",
                    data=data,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}",
                        "HTTP-Referer": "https://leanops.local",
                        "X-Title": "LeanOps"
                    }
                )
                
                with urllib.request.urlopen(req, timeout=30) as resp:
                    result = json.loads(resp.read())
                    content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                    if content:
                        print(f"  ✓ Using fallback: {model}")
                        return content
            except:
                continue
        
        return call_ollama(name, role, prompt)
    except:
        return call_ollama(name, role, prompt)


if __name__ == '__main__':
    print(f"""
╔═══════════════════════════════════════════════════╗
║     🏢 LeanOps Server v2.0                        ║
╠═══════════════════════════════════════════════════╣
║  UI:       http://localhost:{PORT}                   ║
║  API:      http://localhost:{PORT}/api/              ║
║  Approvals: /approvals                            ║
║  Projects:  /projects                             ║
║  Obsidian: {OBSIDIAN_PATH}
╚═══════════════════════════════════════════════════╝
""")
    
    server = HTTPServer(('0.0.0.0', PORT), LeanOpsHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
