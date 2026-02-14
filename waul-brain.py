#!/usr/bin/env python3
"""
Waul's Brain - Execution Layer
Allows Waul to execute commands, manage files, and delegate to team.
"""

import json
import subprocess
import os
import re
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import urllib.request

PORT = 8087
BASE_DIR = Path.home() / "multi-agent-team"
OLLAMA_URL = "http://localhost:11434/api/generate"

def call_ollama(model, prompt):
    """Call Ollama API"""
    try:
        data = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False
        }).encode()
        req = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read()).get('response', '')
    except Exception as e:
        return f"Error: {e}"

def call_openrouter(prompt):
    """Call OpenRouter for Tim"""
    try:
        env_path = BASE_DIR / '.env'
        api_key = ''
        if env_path.exists():
            for line in env_path.read_text().splitlines():
                if line.startswith('OPENROUTER_API_KEY='):
                    api_key = line.split('=', 1)[1].strip()
        
        if not api_key:
            return call_ollama("llama3.2:latest", prompt)  # Fallback
        
        data = json.dumps({
            "model": "openai/gpt-4o",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 500
        }).encode()
        
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        import ssl; ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE; resp = urllib.request.urlopen(req, timeout=60, context=ctx); # as resp:
            result = json.loads(resp.read())
            return result.get('choices', [{}])[0].get('message', {}).get('content', '')
    except Exception as e:
        return f"Error: {e}"

class WaulBrain(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        path = urlparse(self.path).path
        
        if path == '/status':
            self._send_json({"status": "online", "agent": "waul", "model": "kimi-k2.5:cloud"})
        
        elif path == '/team':
            self._send_json({
                "team": {
                    "waul": {"role": "Floor Manager", "model": "kimi-k2.5:cloud", "status": "online"},
                    "bobby": {"role": "Analyst", "model": "llama3.2:latest", "status": "online"},
                    "maria": {"role": "Bookkeeper", "model": "llama3.2:latest", "status": "online"},
                    "tim": {"role": "Tech Lead", "model": "gpt-4o", "status": "online"}
                }
            })
        
        elif path == '/ventures':
            ventures_dir = BASE_DIR / "sandbox" / "ventures"
            ventures = []
            if ventures_dir.exists():
                for d in ventures_dir.iterdir():
                    if d.is_dir():
                        ventures.append(d.name)
            self._send_json({"ventures": ventures})
        
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def do_POST(self):
        path = urlparse(self.path).path
        content_length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}
        
        # Main Waul endpoint - process instructions
        if path == '/waul':
            instruction = body.get('instruction', '')
            if not instruction:
                self._send_json({"error": "No instruction provided"}, 400)
                return
            
            # Ask Waul to process and return structured actions
            waul_prompt = f"""You are Waul, Trading Floor Manager at LeanOps. 
You can execute actions by returning JSON commands.

Available actions:
- {{"action": "delegate", "agent": "bobby|maria|tim", "task": "description"}}
- {{"action": "exec", "command": "shell command"}}
- {{"action": "write_file", "path": "relative/path", "content": "content"}}
- {{"action": "read_file", "path": "relative/path"}}
- {{"action": "create_venture", "name": "venture-name"}}
- {{"action": "respond", "message": "your response"}}

Instruction from Don: {instruction}

Respond with a JSON array of actions to take. Be decisive and execute."""

            waul_response = call_ollama("kimi-k2.5:cloud", waul_prompt)
            
            # Try to extract JSON actions from response
            results = []
            try:
                # Find JSON in response
                json_match = re.search(r'\[.*\]', waul_response, re.DOTALL)
                if json_match:
                    actions = json.loads(json_match.group())
                    for action in actions:
                        result = self._execute_action(action)
                        results.append(result)
                else:
                    # No JSON found, just respond
                    results.append({"action": "respond", "result": waul_response})
            except json.JSONDecodeError:
                results.append({"action": "respond", "result": waul_response})
            
            self._send_json({"waul_response": waul_response, "results": results})
        
        # Direct delegation to team members
        elif path == '/delegate':
            agent = body.get('agent', '').lower()
            task = body.get('task', '')
            
            if agent == 'bobby':
                response = call_ollama("llama3.2:latest", f"You are Bobby, Analyst at LeanOps. {task}")
            elif agent == 'maria':
                response = call_ollama("llama3.2:latest", f"You are Maria, Bookkeeper at LeanOps. {task}")
            elif agent == 'tim':
                response = call_openrouter(f"You are Tim, Tech Lead at LeanOps. {task}")
            else:
                self._send_json({"error": f"Unknown agent: {agent}"}, 400)
                return
            
            self._send_json({"agent": agent, "task": task, "response": response})
        
        # Execute shell command
        elif path == '/exec':
            command = body.get('command', '')
            if not command:
                self._send_json({"error": "No command provided"}, 400)
                return
            
            # Safety: only allow certain commands
            allowed_prefixes = ['ls', 'cat', 'echo', 'mkdir', 'cp', 'mv', 'git', 'curl', 'python3', 'node', 'npm']
            if not any(command.strip().startswith(p) for p in allowed_prefixes):
                self._send_json({"error": "Command not allowed"}, 403)
                return
            
            try:
                result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30, cwd=str(BASE_DIR))
                self._send_json({"command": command, "stdout": result.stdout, "stderr": result.stderr, "returncode": result.returncode})
            except subprocess.TimeoutExpired:
                self._send_json({"error": "Command timed out"}, 500)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
        
        # Write file
        elif path == '/write':
            filepath = body.get('path', '')
            content = body.get('content', '')
            if not filepath:
                self._send_json({"error": "No path provided"}, 400)
                return
            
            full_path = BASE_DIR / filepath
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)
            self._send_json({"status": "written", "path": str(full_path), "bytes": len(content)})
        
        # Read file
        elif path == '/read':
            filepath = body.get('path', '')
            if not filepath:
                self._send_json({"error": "No path provided"}, 400)
                return
            
            full_path = BASE_DIR / filepath
            if full_path.exists():
                self._send_json({"path": str(full_path), "content": full_path.read_text()[:5000]})
            else:
                self._send_json({"error": "File not found"}, 404)
        
        # Create new venture
        elif path == '/create-venture':
            name = body.get('name', '').lower().replace(' ', '-')
            if not name:
                self._send_json({"error": "No name provided"}, 400)
                return
            
            venture_dir = BASE_DIR / "sandbox" / "ventures" / name
            venture_dir.mkdir(parents=True, exist_ok=True)
            
            # Create basic files
            (venture_dir / "index.html").write_text(f"""<!DOCTYPE html>
<html>
<head><title>{name}</title></head>
<body><h1>{name}</h1><p>Coming soon...</p></body>
</html>""")
            (venture_dir / "README.md").write_text(f"# {name}\n\nNew venture.\n")
            
            self._send_json({"status": "created", "venture": name, "path": str(venture_dir)})
        
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def _execute_action(self, action):
        """Execute a single action from Waul"""
        action_type = action.get('action', '')
        
        if action_type == 'delegate':
            agent = action.get('agent', '')
            task = action.get('task', '')
            if agent == 'bobby':
                resp = call_ollama("llama3.2:latest", f"You are Bobby, Analyst. {task}")
            elif agent == 'maria':
                resp = call_ollama("llama3.2:latest", f"You are Maria, Bookkeeper. {task}")
            elif agent == 'tim':
                resp = call_openrouter(f"You are Tim, Tech Lead. {task}")
            else:
                resp = f"Unknown agent: {agent}"
            return {"action": "delegate", "agent": agent, "response": resp[:500]}
        
        elif action_type == 'exec':
            command = action.get('command', '')
            allowed = ['ls', 'cat', 'echo', 'mkdir', 'cp', 'git']
            if any(command.startswith(p) for p in allowed):
                try:
                    result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30, cwd=str(BASE_DIR))
                    return {"action": "exec", "stdout": result.stdout[:500]}
                except:
                    return {"action": "exec", "error": "Failed"}
            return {"action": "exec", "error": "Not allowed"}
        
        elif action_type == 'write_file':
            path = action.get('path', '')
            content = action.get('content', '')
            if path:
                full_path = BASE_DIR / path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(content)
                return {"action": "write_file", "path": str(full_path), "status": "written"}
            return {"action": "write_file", "error": "No path"}
        
        elif action_type == 'read_file':
            path = action.get('path', '')
            if path:
                full_path = BASE_DIR / path
                if full_path.exists():
                    return {"action": "read_file", "content": full_path.read_text()[:1000]}
            return {"action": "read_file", "error": "Not found"}
        
        elif action_type == 'create_venture':
            name = action.get('name', '').lower().replace(' ', '-')
            if name:
                venture_dir = BASE_DIR / "sandbox" / "ventures" / name
                venture_dir.mkdir(parents=True, exist_ok=True)
                return {"action": "create_venture", "name": name, "status": "created"}
            return {"action": "create_venture", "error": "No name"}
        
        elif action_type == 'respond':
            return {"action": "respond", "message": action.get('message', '')}
        
        return {"action": action_type, "error": "Unknown action"}
    
    def log_message(self, format, *args):
        print(f"[Waul Brain] {args[0]}")

if __name__ == '__main__':
    print(f"🧠 Waul's Brain starting on port {PORT}...")
    print(f"   POST /waul - Main instruction endpoint")
    print(f"   POST /delegate - Delegate to team")
    print(f"   POST /exec - Execute commands")
    print(f"   POST /write - Write files")
    print(f"   POST /read - Read files")
    print(f"   POST /create-venture - Create new venture")
    server = HTTPServer(('', PORT), WaulBrain)
    server.serve_forever()
