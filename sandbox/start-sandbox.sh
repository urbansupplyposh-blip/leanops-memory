#!/bin/bash
# Sandbox environment for ventures - ISOLATED from trading floor
# Port range: 9000-9099 (trading floor uses 8080-8089)

SANDBOX_DIR="$HOME/multi-agent-team/sandbox/ventures"
cd "$SANDBOX_DIR"

echo "🧪 Sandbox server starting on port 9000..."
python3 -m http.server 9000
