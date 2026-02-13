#!/bin/bash
# Direct line to Waul - bypasses Claude entirely
# Usage: ./talk-to-waul.sh "your message"

MESSAGE="$1"

if [ -z "$MESSAGE" ]; then
    echo "Usage: ./talk-to-waul.sh \"your message\""
    exit 1
fi

echo "👨‍💼 Waul (kimi-k2.5:cloud):"
curl -s http://localhost:11434/api/generate \
  -d "{
    \"model\": \"kimi-k2.5:cloud\",
    \"prompt\": \"You are Waul, Trading Floor Manager at LeanOps. The CEO (Don) says: $MESSAGE\n\nRespond directly. If you need to delegate to Bobby, Tim, or Maria, say so. Do NOT involve John unless it requires final approval.\",
    \"stream\": false
  }" | jq -r '.response'
