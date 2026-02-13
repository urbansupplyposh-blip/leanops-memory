#!/bin/bash
# Tim's Site Monitor - Runs every 20 minutes
# Checks if site is up, restarts tunnel if down
# No approval needed - autonomous maintenance

LOG_FILE="$HOME/multi-agent-team/ledger/logs/tim-monitor.log"
mkdir -p "$(dirname "$LOG_FILE")"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$LOG_FILE"
    echo "[$(date '+%H:%M:%S')] ⚙️ Tim: $1"
}

check_local_server() {
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/ | grep -q "200"; then
        return 0
    else
        return 1
    fi
}

check_tunnel() {
    if curl -s -o /dev/null -w "%{http_code}" --max-time 10 https://leanops-office.loca.lt/ 2>/dev/null | grep -qE "200|301|302"; then
        return 0
    else
        return 1
    fi
}

restart_tunnel() {
    log "🔧 Restarting tunnel..."
    pkill -f localtunnel 2>/dev/null
    sleep 2
    npx localtunnel --port 8080 --subdomain leanops-office > /dev/null 2>&1 &
    sleep 5
    if check_tunnel; then
        log "✅ Tunnel restored successfully"
    else
        log "⚠️ Tunnel still having issues"
    fi
}

restart_server() {
    log "🔧 Restarting local server..."
    pkill -f "python3.*http.server.*8080" 2>/dev/null
    sleep 2
    cd "$HOME/multi-agent-team/office" && python3 -m http.server 8080 > /dev/null 2>&1 &
    sleep 3
    if check_local_server; then
        log "✅ Server restored successfully"
    else
        log "⚠️ Server still having issues"
    fi
}

# Main check
log "🔍 Running health check..."

# Check local server
if ! check_local_server; then
    log "❌ Local server DOWN on port 8080"
    restart_server
else
    log "✅ Local server OK"
fi

# Check tunnel
if ! check_tunnel; then
    log "❌ Tunnel DOWN or unreachable"
    restart_tunnel
else
    log "✅ Tunnel OK"
fi

# Check sandbox server (port 8090)
if ! curl -s -o /dev/null -w "%{http_code}" http://localhost:8090/ | grep -q "200"; then
    log "❌ Sandbox server DOWN on port 8090"
    log "🔧 Restarting sandbox server..."
    pkill -f "http.server 8090" 2>/dev/null
    sleep 2
    cd "$HOME/multi-agent-team/sandbox/ventures" && python3 -m http.server 8090 > /dev/null 2>&1 &
    sleep 3
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8090/ | grep -q "200"; then
        log "✅ Sandbox server restored"
    else
        log "⚠️ Sandbox server still having issues"
    fi
else
    log "✅ Sandbox server OK"
fi

log "✅ Health check complete"
