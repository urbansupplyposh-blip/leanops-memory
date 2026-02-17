#!/bin/bash
# Start LeanOps Server with Cron Jobs Dashboard

echo "🏢 Starting LeanOps Server..."
cd ~/multi-agent-team

# Initialize cron jobs database
echo "🔧 Initializing cron jobs database..."
python3 << 'PYEOF'
import sys
sys.path.insert(0, '.')
from cron_jobs import init_db, sync_from_gateway
init_db()
result = sync_from_gateway()
print(f"✅ DB initialized. Sync result: {result}")
PYEOF

# Check if server is already running
if lsof -Pi :8086 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠️  Server already running on port 8086"
    echo "   Stopping old server..."
    kill $(lsof -t -i:8086) 2>/dev/null
    sleep 1
fi

# Start server in background
echo "🚀 Starting server on http://localhost:8086"
nohup python3 server.py > server.log 2>&1 &
echo $! > server.pid

sleep 2

# Quick health check
if curl -s http://localhost:8086/ >/dev/null 2>&1; then
    echo ""
    echo "✅ Server is up!"
    echo ""
    echo "  📊 Office Dashboard:  http://localhost:8086/"
    echo "  ⏰ Cron Jobs:         http://localhost:8086/cron.html"
    echo "  🔧 API:               http://localhost:8086/api/cron/jobs"
    echo ""
    echo "  Logs: tail -f ~/multi-agent-team/server.log"
else
    echo "⚠️  Server may have failed to start. Check server.log"
fi
