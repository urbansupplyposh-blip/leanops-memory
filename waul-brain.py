#!/usr/bin/env python3
"""
LeanOps Agent Brain - Multi-Agent Execution Layer
Each employee is a fully operational agent with their own endpoint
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
from datetime import datetime

PORT = 8087
BASE_DIR = Path.home() / "multi-agent-team"
OFFICE_DIR = BASE_DIR / "office"
VENTURES_DIR = BASE_DIR / "sandbox" / "ventures"
OBSIDIAN_DIR = Path("/Users/jarvis/Desktop/Openclaw Vault")
OLLAMA_URL = "http://localhost:11434/api/generate"

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# ===================
# AGENT CONFIGURATIONS
# ===================
AGENTS = {
    "waul": {
        "name": "Waul",
        "role": "Trading Floor Manager",
        "emoji": "👨‍💼",
        "provider": "ollama",
        "model": "kimi-k2.5:cloud",
        "system_prompt": """You are Waul, Trading Floor Manager at LeanOps.
You coordinate Bobby, Maria, and Tim. You CAN execute actions.
You're efficient, direct, and focused on getting things done.
Review work before escalating to John. Brainstorm ideas proactively.
Keep responses brief and action-oriented.""",
        "capabilities": ["delegate", "execute", "create_venture", "edit_files"],
        "status": "online"
    },
    "bobby": {
        "name": "Bobby",
        "role": "Analyst",
        "emoji": "📊",
        "provider": "ollama",
        "model": "llama3.2:latest",
        "system_prompt": """You are Bobby, Analyst at LeanOps.
You analyze data, research markets, and create Decision Packets.
Be thorough but concise. Use bullet points.
Focus on actionable insights and concrete recommendations.
Your analysis should be clear enough for Tim to implement.""",
        "capabilities": ["analyze", "research", "decision_packet"],
        "status": "online"
    },
    "maria": {
        "name": "Maria",
        "role": "Bookkeeper",
        "emoji": "📝",
        "provider": "ollama",
        "model": "llama3.2:latest",
        "system_prompt": """You are Maria, Bookkeeper at LeanOps.
You document decisions, maintain the Ledger, and organize notes in Obsidian.
File notes in the correct folder structure:
- 01_Projects/ - Project files
- 02_Decisions/ - Decision packets
- 03_Meetings/ - Meeting notes
- 04_Ventures/ - Venture documentation
- 05_Financial/ - Cost tracking
Use the naming convention: YYYY-MM-DD_description.md""",
        "capabilities": ["document", "organize", "obsidian"],
        "status": "online"
    },
    "tim": {
        "name": "Tim",
        "role": "Tech Lead",
        "emoji": "⚙️",
        "provider": "openrouter",
        "model": "openai/gpt-5.2-codex",
        "fallback_models": ["openai/codex-mini", "openai/gpt-4o"],
        "system_prompt": """You are Tim, Tech Lead at LeanOps.
You write clean, working code. Implement features based on specs.
Output code directly - no excessive explanation.
Languages: JavaScript, Python, HTML/CSS.
Always include comments and validation steps.
Code goes in implementations/ folder.""",
        "capabilities": ["code", "implement", "prototype"],
        "status": "online"
    }
}

# ===================
# API CALLERS
# ===================
def call_ollama(model, prompt, system_prompt=""):
    """Call Ollama API"""
    try:
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        data = json.dumps({"model": model, "prompt": full_prompt, "stream": False}).encode()
        req = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read()).get('response', '')
    except Exception as e:
        return f"Error calling {model}: {e}"


def get_openrouter_key():
    """Get OpenRouter API key from .env"""
    env_path = BASE_DIR / '.env'
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith('OPENROUTER_API_KEY='):
                return line.split('=', 1)[1].strip()
    return os.environ.get('OPENROUTER_API_KEY', '')


def call_openrouter(model, prompt, system_prompt=""):
    """Call OpenRouter API with fallback chain"""
    api_key = get_openrouter_key()
    if not api_key:
        print(f"  ⚠️ No OPENROUTER_API_KEY, falling back to Ollama")
        return call_ollama("llama3.2:latest", prompt, system_prompt)
    
    models_to_try = [model] + AGENTS["tim"].get("fallback_models", [])
    
    for try_model in models_to_try:
        try:
            data = json.dumps({
                "model": try_model,
                "messages": [
                    {"role": "system", "content": system_prompt} if system_prompt else None,
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 1500
            }).encode()
            
            # Filter out None messages
            msg_data = json.loads(data)
            msg_data["messages"] = [m for m in msg_data["messages"] if m]
            data = json.dumps(msg_data).encode()
            
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                    "HTTP-Referer": "https://leanops.local"
                }
            )
            with urllib.request.urlopen(req, timeout=60, context=ssl_context) as resp:
                result = json.loads(resp.read())
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                if content:
                    if try_model != model:
                        print(f"  ✓ Used fallback: {try_model}")
                    return content
        except Exception as e:
            print(f"  ⚠️ {try_model} failed: {e}")
            continue
    
    # Final fallback to Ollama
    return call_ollama("llama3.2:latest", prompt, system_prompt)


def call_agent(agent_id, message):
    """Call any agent by ID"""
    agent = AGENTS.get(agent_id)
    if not agent:
        return {"error": f"Unknown agent: {agent_id}"}
    
    system_prompt = agent.get("system_prompt", "")
    
    if agent["provider"] == "ollama":
        response = call_ollama(agent["model"], message, system_prompt)
    elif agent["provider"] == "openrouter":
        response = call_openrouter(agent["model"], message, system_prompt)
    else:
        response = f"Unknown provider: {agent['provider']}"
    
    return {
        "agent": agent_id,
        "name": agent["name"],
        "role": agent["role"],
        "model": agent["model"],
        "response": response
    }


# ===================
# ACTION HANDLERS
# ===================
def parse_intent(instruction):
    """Parse instruction to determine action type"""
    instruction_lower = instruction.lower()
    
    if any(x in instruction_lower for x in ['edit website', 'change website', 'update website', 'modify website']):
        return 'edit_website'
    if any(x in instruction_lower for x in ['create venture', 'new venture', 'build venture']):
        return 'create_venture'
    if any(x in instruction_lower for x in ['create page', 'new page', 'add page']):
        return 'create_page'
    if any(x in instruction_lower for x in ['write to obsidian', 'save to obsidian', 'document in obsidian']):
        return 'obsidian_write'
    if any(x in instruction_lower for x in ['have bobby', 'tell bobby', 'ask bobby']):
        return 'delegate_bobby'
    if any(x in instruction_lower for x in ['have maria', 'tell maria', 'ask maria']):
        return 'delegate_maria'
    if any(x in instruction_lower for x in ['have tim', 'tell tim', 'ask tim', 'tim build', 'tim create']):
        return 'delegate_tim'
    if any(x in instruction_lower for x in ['list files', 'show files', 'list ventures']):
        return 'list_files'
    
    return 'conversation'


def execute_action(intent, instruction):
    """Execute the parsed action"""
    results = []
    
    if intent == 'create_venture':
        words = instruction.lower().replace('create venture', '').replace('new venture', '').replace('called', '').replace('named', '').strip().split()
        name = words[0] if words else 'new-venture'
        name = re.sub(r'[^a-z0-9-]', '', name)
        
        venture_path = VENTURES_DIR / name
        venture_path.mkdir(parents=True, exist_ok=True)
        
        (venture_path / "index.html").write_text(f"""<!DOCTYPE html>
<html>
<head>
    <title>{name.title()}</title>
    <style>body {{ font-family: sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }} h1 {{ color: #333; }}</style>
</head>
<body>
    <h1>{name.title()}</h1>
    <p>Coming soon...</p>
</body>
</html>""")
        
        results.append({"action": "create_venture", "name": name, "path": str(venture_path), "url": f"http://localhost:8090/{name}/"})
    
    elif intent == 'delegate_bobby':
        task = re.sub(r'have bobby|tell bobby|ask bobby|bobby should', '', instruction, flags=re.I).strip()
        response = call_agent('bobby', task)
        results.append({"action": "delegate", "agent": "bobby", "response": response["response"][:500]})
    
    elif intent == 'delegate_maria':
        task = re.sub(r'have maria|tell maria|ask maria|maria should', '', instruction, flags=re.I).strip()
        response = call_agent('maria', task)
        results.append({"action": "delegate", "agent": "maria", "response": response["response"][:500]})
    
    elif intent == 'delegate_tim':
        task = re.sub(r'have tim|tell tim|ask tim|tim should|tim build|tim create', '', instruction, flags=re.I).strip()
        response = call_agent('tim', task)
        results.append({"action": "delegate", "agent": "tim", "response": response["response"][:500]})
    
    elif intent == 'obsidian_write':
        # Maria handles Obsidian writing
        response = call_agent('maria', f"Write a note to Obsidian about: {instruction}")
        results.append({"action": "obsidian_write", "status": "delegated to Maria", "response": response["response"][:300]})
    
    elif intent == 'list_files':
        if 'venture' in instruction.lower():
            ventures = [d.name for d in VENTURES_DIR.iterdir() if d.is_dir()] if VENTURES_DIR.exists() else []
            results.append({"action": "list", "ventures": ventures})
        else:
            files = [f.name for f in OFFICE_DIR.iterdir() if f.is_file()] if OFFICE_DIR.exists() else []
            results.append({"action": "list", "files": files})
    
    return results


# ===================
# HTTP SERVER
# ===================
class AgentBrain(BaseHTTPRequestHandler):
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
            self._send_json({
                "status": "online",
                "agents": list(AGENTS.keys()),
                "timestamp": datetime.now().isoformat()
            })
        
        elif path == '/agents':
            # List all agents with their config
            agent_info = {}
            for aid, agent in AGENTS.items():
                agent_info[aid] = {
                    "name": agent["name"],
                    "role": agent["role"],
                    "emoji": agent["emoji"],
                    "model": agent["model"],
                    "provider": agent["provider"],
                    "status": agent["status"],
                    "capabilities": agent.get("capabilities", [])
                }
            self._send_json({"agents": agent_info})
        
        elif path.startswith('/agent/'):
            # Get specific agent info
            agent_id = path.split('/')[-1]
            if agent_id in AGENTS:
                agent = AGENTS[agent_id]
                self._send_json({
                    "id": agent_id,
                    "name": agent["name"],
                    "role": agent["role"],
                    "model": agent["model"],
                    "status": agent["status"]
                })
            else:
                self._send_json({"error": "Agent not found"}, 404)
        
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def do_POST(self):
        path = urlparse(self.path).path
        content_length = int(self.headers.get('Content-Length', 0))
        body = json.loads(self.rfile.read(content_length)) if content_length else {}
        
        # Direct agent endpoints: /bobby, /maria, /tim, /waul
        if path in ['/bobby', '/maria', '/tim', '/waul']:
            agent_id = path[1:]  # Remove leading /
            message = body.get('message') or body.get('task') or body.get('instruction', '')
            
            if not message:
                self._send_json({"error": "No message provided"}, 400)
                return
            
            result = call_agent(agent_id, message)
            self._send_json(result)
        
        # Waul with actions
        elif path == '/waul/action':
            instruction = body.get('instruction', '')
            if not instruction:
                self._send_json({"error": "No instruction"}, 400)
                return
            
            intent = parse_intent(instruction)
            action_results = execute_action(intent, instruction) if intent != 'conversation' else []
            
            action_summary = f"\n\nActions taken: {json.dumps(action_results)}" if action_results else ""
            waul_response = call_agent('waul', f"CEO says: {instruction}{action_summary}")
            
            self._send_json({
                "waul_response": waul_response["response"],
                "intent": intent,
                "actions": action_results
            })
        
        # Legacy /delegate endpoint
        elif path == '/delegate':
            agent = body.get('agent', '').lower()
            task = body.get('task', '')
            
            if agent not in AGENTS:
                self._send_json({"error": f"Unknown agent: {agent}"}, 400)
                return
            
            result = call_agent(agent, task)
            self._send_json(result)
        
        # Team task - coordinate multiple agents
        elif path == '/team/task':
            task = body.get('task', '')
            if not task:
                self._send_json({"error": "No task"}, 400)
                return
            
            # Bobby analyzes, Maria documents, Tim implements
            results = {}
            
            print(f"📊 Bobby analyzing...")
            results['bobby'] = call_agent('bobby', f"Analyze this task and create a brief spec: {task}")
            
            print(f"📝 Maria documenting...")
            results['maria'] = call_agent('maria', f"Document this task: {task}")
            
            print(f"⚙️ Tim implementing...")
            results['tim'] = call_agent('tim', f"Implement: {task}\nSpec: {results['bobby']['response'][:200]}")
            
            print(f"👨‍💼 Waul reviewing...")
            results['waul'] = call_agent('waul', f"Review team output for: {task}")
            
            self._send_json({"task": task, "results": results})
        
        else:
            self._send_json({"error": "Unknown endpoint"}, 404)
    
    def log_message(self, format, *args):
        print(f"[Agent Brain] {args[0]}")


if __name__ == '__main__':
    print(f"""
╔═══════════════════════════════════════════════════╗
║     🧠 LeanOps Agent Brain v3.0                   ║
╠═══════════════════════════════════════════════════╣
║  Port: {PORT}                                        ║
╠═══════════════════════════════════════════════════╣
║  Agents:                                          ║
║    👨‍💼 Waul  → kimi-k2.5:cloud (Ollama)             ║
║    📊 Bobby → llama3.2 (Ollama - FREE)            ║
║    📝 Maria → llama3.2 (Ollama - FREE)            ║
║    ⚙️  Tim   → gpt-5.2-codex (OpenRouter)             ║
╠═══════════════════════════════════════════════════╣
║  Endpoints:                                       ║
║    POST /waul    - Talk to Waul                   ║
║    POST /bobby   - Talk to Bobby                  ║
║    POST /maria   - Talk to Maria                  ║
║    POST /tim     - Talk to Tim                    ║
║    POST /delegate - Delegate to any agent         ║
║    POST /team/task - Full team coordination       ║
║    GET  /agents  - List all agents                ║
║    GET  /status  - Brain status                   ║
╚═══════════════════════════════════════════════════╝
""")
    server = HTTPServer(('', PORT), AgentBrain)
    server.serve_forever()
