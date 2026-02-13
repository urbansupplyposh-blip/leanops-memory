#!/bin/bash
# Direct chat with Waul - No Claude involved

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "👨‍💼 WAUL - Trading Floor Manager"
echo "Model: kimi-k2.5:cloud"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Type your message and press Enter."
echo "Type 'exit' to quit."
echo ""

SYSTEM="You are Waul, Trading Floor Manager at LeanOps. You manage Bobby (Analyst), Maria (Bookkeeper), and Tim (Tech Lead). You report to Don (CEO). Only escalate to John (VP) for final approvals. Be efficient and direct."

while true; do
    echo -n "Don: "
    read -r INPUT
    
    if [ "$INPUT" = "exit" ] || [ "$INPUT" = "quit" ]; then
        echo "Waul: Signing off, Boss."
        exit 0
    fi
    
    if [ -z "$INPUT" ]; then
        continue
    fi
    
    echo -n "👨‍💼 Waul: "
    curl -s http://localhost:11434/api/generate \
      -d "{\"model\":\"kimi-k2.5:cloud\",\"prompt\":\"$SYSTEM\n\nDon says: $INPUT\",\"stream\":false}" \
      | jq -r '.response'
    echo ""
done
