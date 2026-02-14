#!/usr/bin/env python3
"""
Waul's Brain - Execution Layer with Action Capability
Waul can now execute real actions: edit files, delegate, run commands
"""

import json
import subprocess
import os
import re
import ssl
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import urllib.request

PORT = 8087
BASE_DIR = Path.home() / "multi-agent-team"
OFFICE_DIR = BASE_DIR / "office"
VENTURES_DIR = BASE_DIR / "sandbox" / "ventures"
OLLAMA_URL = "http://localhost:11434/api/generate"

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

def call_ollama(model, prompt):
    """Call Ollama API"""
    try:
        data = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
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
            return call_ollama("llama3.2:latest", prompt)
        
        data = json.dumps({
            "model": "openai/gpt-5.2-codex",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000
        }).encode()
        
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=data,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        )
        with urllib.request.urlopen(req, timeout=60, context=ssl_context) as resp:
            result = json.loads(resp.read())
            return result.get('choices', [{}])[0].get('message', {}).get('content', '')
    except Exception as e:
        return call_ollama("llama3.2:latest", f"You are Tim, Tech Lead. {prompt}")

def parse_intent(instruction):
    """Parse instruction to determine action type"""
    instruction_lower = instruction.lower()
    
    # Edit website
    if any(x in instruction_lower for x in ['edit website', 'change website', 'update website', 'modify website', 'edit the website', 'change the website']):
        return 'edit_website'
    
    # Edit specific file
    if any(x in instruction_lower for x in ['edit file', 'modify file', 'change file', 'update file']):
        return 'edit_file'
    
    # Create venture
    if any(x in instruction_lower for x in ['create venture', 'new venture', 'build venture', 'start venture', 'make venture']):
        return 'create_venture'
    
    # Create page
    if any(x in instruction_lower for x in ['create page', 'new page', 'add page', 'make page']):
        return 'create_page'
    
    # Delegate to team
    if any(x in instruction_lower for x in ['have bobby', 'tell bobby', 'ask bobby', 'bobby should']):
        return 'delegate_bobby'
    if any(x in instruction_lower for x in ['have maria', 'tell maria', 'ask maria', 'maria should']):
        return 'delegate_maria'
    if any(x in instruction_lower for x in ['have tim', 'tell tim', 'ask tim', 'tim should', 'tim build', 'tim create', 'tim code']):
        return 'delegate_tim'
    
    # List files
    if any(x in instruction_lower for x in ['list files', 'show files', 'what files', 'list ventures', 'show ventures']):
        return 'list_files'
    
    # Run command
    if any(x in instruction_lower for x in ['run command', 'execute', 'run ']):
        return 'run_command'
    
    return 'conversation'

def execute_action(intent, instruction):
    """Execute the parsed action"""
    results = []
    
    if intent == 'edit_website':
        # Ask Tim to generate the edit
        tim_response = call_openrouter(f"""You are Tim, Tech Lead. The CEO wants to edit the website.
Instruction: {instruction}

The main website file is at ~/multi-agent-team/office/index.html
Generate the specific code changes needed. Be precise about what HTML/CSS/JS to add or modify.
If it's a simple change, provide the exact code snippet.""")
        
        results.append({
            "action": "edit_website",
            "status": "Tim analyzed the request",
            "tim_response": tim_response[:500]
        })
        
        # Try to extract and apply code if Tim provided it
        if '```' in tim_response:
            results.append({
                "action": "code_ready",
                "message": "Tim provided code. Say 'apply it' to have me update the file, or give more specific instructions."
            })
    
    elif intent == 'create_venture':
        # Extract venture name
        words = instruction.lower().replace('create venture', '').replace('new venture', '').replace('called', '').replace('named', '').strip().split()
        name = words[0] if words else 'new-venture'
        name = re.sub(r'[^a-z0-9-]', '', name)
        
        venture_path = VENTURES_DIR / name
        venture_path.mkdir(parents=True, exist_ok=True)
        
        # Create basic files
        (venture_path / "index.html").write_text(f"""<!DOCTYPE html>
<html>
<head>
    <title>{name.title()}</title>
    <style>
        body {{ font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }}
        h1 {{ color: #333; }}
    </style>
</head>
<body>
    <h1>{name.title()}</h1>
    <p>Coming soon...</p>
</body>
</html>""")
        
        (venture_path / "README.md").write_text(f"# {name.title()}\n\nNew venture created by Waul.\n")
        
        results.append({
            "action": "create_venture",
            "name": name,
            "path": str(venture_path),
            "url": f"http://localhost:8090/{name}/",
            "status": "created"
        })
    
    elif intent == 'create_page':
        # Extract page details from instruction
        tim_response = call_openrouter(f"""You are Tim. Create a simple HTML page based on this request:
{instruction}

Output ONLY the HTML code, no explanation. Make it look good with inline CSS.""")
        
        # Try to save the page
        page_name = "new-page"
        words = instruction.lower().split()
        for i, w in enumerate(words):
            if w in ['called', 'named'] and i+1 < len(words):
                page_name = re.sub(r'[^a-z0-9-]', '', words[i+1])
                break
        
        page_path = OFFICE_DIR / f"{page_name}.html"
        if '<!DOCTYPE' in tim_response or '<html' in tim_response:
            page_path.write_text(tim_response)
            results.append({
                "action": "create_page",
                "path": str(page_path),
                "url": f"http://localhost:8080/{page_name}.html",
                "status": "created"
            })
        else:
            results.append({
                "action": "create_page",
                "status": "Tim's response",
                "content": tim_response[:500]
            })
    
    elif intent == 'delegate_bobby':
        task = instruction.lower().replace('have bobby', '').replace('tell bobby', '').replace('ask bobby', '').replace('bobby should', '').strip()
        response = call_ollama("llama3.2:latest", f"You are Bobby, Analyst at LeanOps. {task}")
        results.append({"action": "delegate", "agent": "bobby", "response": response[:500]})
    
    elif intent == 'delegate_maria':
        task = instruction.lower().replace('have maria', '').replace('tell maria', '').replace('ask maria', '').replace('maria should', '').strip()
        response = call_ollama("llama3.2:latest", f"You are Maria, Bookkeeper at LeanOps. {task}")
        results.append({"action": "delegate", "agent": "maria", "response": response[:500]})
    
    elif intent == 'delegate_tim':
        task = instruction.lower().replace('have tim', '').replace('tell tim', '').replace('ask tim', '').replace('tim should', '').strip()
        response = call_openrouter(f"You are Tim, Tech Lead at LeanOps. {task}")
        results.append({"action": "delegate", "agent": "tim", "response": response[:500]})
    
    elif intent == 'list_files':
        if 'venture' in instruction.lower():
            ventures = [d.name for d in VENTURES_DIR.iterdir() if d.is_dir()] if VENTURES_DIR.exists() else []
            results.append({"action": "list", "ventures": ventures})
        else:
            files = [f.name for f in OFFICE_DIR.iterdir() if f.is_file()] if OFFICE_DIR.exists() else []
            results.append({"action": "list", "files": files})
    
    elif intent == 'run_command':
        # Extract command - be careful with this
        cmd = instruction.lower().replace('run command', '').replace('execute', '').strip()
        allowed = ['ls', 'cat', 'echo', 'git status', 'git log']
        if any(cmd.startswith(a) for a in allowed):
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10, cwd=str(BASE_DIR))
                results.append({"action": "exec", "command": cmd, "output": result.stdout[:500]})
            except Exception as e:
                results.append({"action": "exec", "error": str(e)})
        else:
            results.append({"action": "exec", "error": "Command not in allowlist"})
    
    return results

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
            self._send_json({"status": "online", "agent": "waul", "model": "kimi-k2.5:cloud", "actions_enabled": True})
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def do_POST(self):
        path = urlparse(self.path).path
        content_length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}
        
        if path == '/waul':
            instruction = body.get('instruction', '')
            if not instruction:
                self._send_json({"error": "No instruction"}, 400)
                return
            
            # Parse intent and execute actions
            intent = parse_intent(instruction)
            action_results = []
            
            if intent != 'conversation':
                action_results = execute_action(intent, instruction)
            
            # Get Waul's conversational response
            action_summary = ""
            if action_results:
                action_summary = f"\n\nActions taken: {json.dumps(action_results, indent=2)}"
            
            waul_response = call_ollama("kimi-k2.5:cloud", 
                f"""You are Waul, Trading Floor Manager at LeanOps. You CAN execute actions.
                
The CEO says: {instruction}

{f"You executed these actions: {action_summary}" if action_results else ""}

Respond helpfully. If you took actions, summarize what you did. Be brief and direct.""")
            
            self._send_json({
                "waul_response": waul_response,
                "intent": intent,
                "actions": action_results
            })
        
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
                self._send_json({"error": f"Unknown agent"}, 400)
                return
            
            self._send_json({"agent": agent, "response": response})
        
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def log_message(self, format, *args):
        print(f"[Waul] {args[0]}")

if __name__ == '__main__':
    print(f"🧠 Waul Brain v2.0 - Actions Enabled")
    print(f"   Port: {PORT}")
    print(f"   Actions: edit_website, create_venture, create_page, delegate, list_files, run_command")
    server = HTTPServer(('', PORT), WaulBrain)
    server.serve_forever()
