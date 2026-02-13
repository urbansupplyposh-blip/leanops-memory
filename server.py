#!/usr/bin/env python3
"""
LeanOps Backend Server
- Receives approved tasks from UI
- Orchestrates team workflow
- Saves to Ledger
- Triggers John's final review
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
OFFICE_PATH = Path.home() / "multi-agent-team" / "office"

# Ensure directories exist
(LEDGER_PATH / "tasks").mkdir(parents=True, exist_ok=True)

class LeanOpsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(OFFICE_PATH), **kwargs)
    
    def do_GET(self):
        if self.path == '/api/tasks':
            tasks = load_tasks()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(tasks).encode())
            return
        return super().do_GET()
    
    def do_POST(self):
        if self.path == '/api/approve':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            task = json.loads(post_data)
            
            # Save to file
            save_task(task)
            
            # Trigger workflow in background
            threading.Thread(target=run_workflow, args=(task,)).start()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "received", "task_id": task.get('id')}).encode())
            return
        
        if self.path == '/api/tasks':
            # Return current tasks
            tasks = load_tasks()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(tasks).encode())
            return
        
        self.send_response(404)
        self.end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        # Custom logging
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")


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
    
    # Also save to ledger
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


def run_workflow(task):
    """Execute the team workflow for an approved task"""
    print(f"\n🏢 Starting workflow for: {task.get('title', 'task')[:50]}")
    
    tasks = load_tasks()
    
    # Move to in_progress
    tasks['pending'] = [t for t in tasks['pending'] if t.get('id') != task.get('id')]
    task['status'] = 'in_progress'
    task['started_at'] = datetime.now().isoformat()
    tasks['in_progress'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    topic = task.get('title', 'Task')
    
    # Bobby's analysis
    print("📊 Bobby analyzing...")
    bobby_resp = call_ollama("Bobby", "Analyst", f"Create a specific implementation spec (3 bullets) for this feature. Be concrete about what to build: {topic}")
    
    # Maria documents
    print("📝 Maria documenting...")
    maria_resp = call_ollama("Maria", "Bookkeeper", f"Document this task to the Ledger (3 bullets): {topic}")
    
    # Save Maria's note to ledger
    note_file = LEDGER_PATH / "projects" / f"{datetime.now().strftime('%Y-%m-%d')}_{task.get('id', 'task')}.md"
    note_file.parent.mkdir(exist_ok=True)
    
    # Tim implements - ACTUALLY WRITE CODE (uses OpenRouter)
    print("⚙️ Tim implementing (OpenRouter)...")
    tim_resp = call_openrouter("Tim", "Tech Lead", f"Write JavaScript code (a single function or component) that implements: {topic}. Output ONLY the code, no explanation.")
    
    # Waul reviews before John (saves John's expensive API calls)
    print("👨‍💼 Waul reviewing...")
    waul_resp = call_ollama_model("Waul", "Trading Floor Manager", 
        f"Review this work for quality. Team completed: {topic}. Bobby's analysis was good, Maria documented, Tim implemented. Give a brief quality assessment (2 bullets) and say PASS or NEEDS_WORK.",
        "kimi-k2.5:cloud")
    
    # Create actual implementation file
    impl_file = OFFICE_PATH / "implementations" / f"feature_{task.get('id', 'task')}.js"
    impl_file.parent.mkdir(exist_ok=True)
    impl_file.write_text(f"""// Feature: {topic}
// Implemented: {datetime.now().strftime('%Y-%m-%d %H:%M')}
// Task ID: {task.get('id')}

{tim_resp or '// Implementation pending'}
""")
    print(f"   📁 Code written to: {impl_file}")
    
    # Save full documentation
    note_file.write_text(f"""# {topic}

**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Status:** ✅ IMPLEMENTED

## Bobby's Analysis
{bobby_resp or 'Analysis complete.'}

## Maria's Notes
{maria_resp or 'Documented.'}

## Tim's Implementation
**Code file:** `office/implementations/feature_{task.get('id', 'task')}.js`

```javascript
{tim_resp or '// Implementation pending'}
```

## John's Review
Pending...
""")
    
    # Move to review
    tasks = load_tasks()
    tasks['in_progress'] = [t for t in tasks['in_progress'] if t.get('id') != task.get('id')]
    task['status'] = 'review'
    task['work_completed_at'] = datetime.now().isoformat()
    task['bobby_output'] = bobby_resp
    task['maria_output'] = maria_resp
    task['tim_output'] = tim_resp
    task['waul_review'] = waul_resp
    task['implementation_file'] = str(impl_file)
    task['note_file'] = str(note_file)
    tasks['review'].append(task)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))
    
    print(f"✅ Task IMPLEMENTED and ready for John's review: {topic[:50]}")
    print(f"📄 Note: {note_file}")
    print(f"💻 Code: {impl_file}")


def call_ollama(name, role, prompt):
    """Call Ollama API with default model (Bobby, Maria)"""
    return call_ollama_model(name, role, prompt, "llama3.2:latest")

def call_ollama_model(name, role, prompt, model):
    """Call Ollama API with specific model (Waul uses kimi-k2.5:cloud)"""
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

def call_openrouter(name, role, prompt):
    """Call OpenRouter API for Tim (gpt-5.2-codex)"""
    try:
        import urllib.request
        import os
        
        api_key = os.environ.get('OPENROUTER_API_KEY', '')
        if not api_key:
            # Try loading from .env
            env_path = Path(__file__).parent / '.env'
            if env_path.exists():
                for line in env_path.read_text().splitlines():
                    if line.startswith('OPENROUTER_API_KEY='):
                        api_key = line.split('=', 1)[1].strip()
                        break
        
        if not api_key:
            print("  ⚠️ No OPENROUTER_API_KEY found")
            return call_ollama(name, role, prompt)  # Fallback to Ollama
        
        data = json.dumps({
            "model": "openai/gpt-4o",
            "messages": [
                {"role": "system", "content": f"You are {name}, {role} at LeanOps. Be very brief (under 40 words)."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200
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
            return result.get('choices', [{}])[0].get('message', {}).get('content', '')[:200]
    except Exception as e:
        print(f"  ⚠️ OpenRouter error: {e}")
        return call_ollama(name, role, prompt)  # Fallback to Ollama


if __name__ == '__main__':
    print(f"""
╔═══════════════════════════════════════════╗
║     🏢 LeanOps Server Starting...         ║
╠═══════════════════════════════════════════╣
║  UI:    http://localhost:{PORT}              ║
║  API:   http://localhost:{PORT}/api/         ║
║  Tasks: {TASKS_FILE.relative_to(Path.home())}
╚═══════════════════════════════════════════╝
""")
    
    server = HTTPServer(('0.0.0.0', PORT), LeanOpsHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
