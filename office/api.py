#!/usr/bin/env python3
"""Simple API to persist approved tasks and ledger updates"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import os
from datetime import datetime

LEDGER_PATH = os.path.expanduser("~/multi-agent-team/ledger")

class APIHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/api/task':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            task = json.loads(post_data)
            
            # Save to ledger
            filename = f"{datetime.now().strftime('%Y-%m-%d_%H%M')}_{task.get('id', 'task')}.md"
            filepath = os.path.join(LEDGER_PATH, "projects", filename)
            
            with open(filepath, 'w') as f:
                f.write(f"# Task: {task.get('title', 'Untitled')}\n\n")
                f.write(f"**Status:** {task.get('status', 'pending')}\n")
                f.write(f"**Submitted:** {task.get('createdAt', datetime.now().isoformat())}\n\n")
                f.write("## Description\n")
                f.write(task.get('title', '') + "\n")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"saved": filepath}).encode())
            return
        
        if self.path == '/api/ledger':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            entry = json.loads(post_data)
            
            # Update current context
            filepath = os.path.join(LEDGER_PATH, "context", "current.md")
            with open(filepath, 'a') as f:
                f.write(f"\n## {entry.get('topic', 'Update')} ({datetime.now().strftime('%H:%M')})\n")
                f.write(entry.get('content', '') + "\n")
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"updated": True}).encode())
            return
        
        self.send_response(404)
        self.end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

if __name__ == '__main__':
    os.makedirs(os.path.join(LEDGER_PATH, "projects"), exist_ok=True)
    server = HTTPServer(('localhost', 8081), APIHandler)
    print("API server running on http://localhost:8081")
    server.serve_forever()
