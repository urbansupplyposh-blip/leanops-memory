#!/bin/bash
# LeanOps HQ - Start all services

echo "🏢 Starting LeanOps HQ..."

cd ~/multi-agent-team

# Kill any existing processes
pkill -f "http.server 8080" 2>/dev/null
pkill -f "http.server 8090" 2>/dev/null
pkill -f "http.server 8091" 2>/dev/null
pkill -f "server.py" 2>/dev/null
pkill -f "waul-brain.py" 2>/dev/null
sleep 2

# Ensure preview directory exists
mkdir -p ~/multi-agent-team/preview

# Start office UI (port 8080)
echo "📺 Starting Office UI on port 8080..."
cd ~/multi-agent-team/office && python3 -m http.server 8080 > /dev/null 2>&1 &

# Start sandbox/production (port 8090)
echo "🧪 Starting Sandbox on port 8090..."
cd ~/multi-agent-team/sandbox/ventures && python3 -m http.server 8090 > /dev/null 2>&1 &

# Start preview site (port 8091) - unapproved work
echo "🔬 Starting Preview Site on port 8091..."
cd ~/multi-agent-team/office && python3 -m http.server 8091 > /dev/null 2>&1 &

# Start API server (port 8086)
echo "⚙️ Starting API server on port 8086..."
cd ~/multi-agent-team && python3 server.py > /tmp/leanops-api.log 2>&1 &

# Start Waul's brain (port 8087)
echo "🧠 Starting Waul's Brain on port 8087..."
cd ~/multi-agent-team && python3 waul-brain.py > /tmp/waul-brain.log 2>&1 &

sleep 3

echo ""
echo "✅ All services started!"
echo ""
echo "   🏢 Office UI:    http://localhost:8080"
echo "   🧪 Sandbox:      http://localhost:8090"
echo "   🔬 Preview:      http://localhost:8091"
echo "   ⚙️ API Server:   http://localhost:8086"
echo "   🧠 Waul Brain:   http://localhost:8087"
echo ""
echo "Open http://localhost:8080 to access LeanOps HQ"
