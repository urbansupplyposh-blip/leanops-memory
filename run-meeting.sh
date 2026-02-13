#!/bin/bash
# LeanOps First Meeting - Office Revamp for Online Business
# ==========================================================

TOPIC="${1:-Office Revamp for Online Business Goals}"
OUTPUT_DIR="$HOME/multi-agent-team/meetings"
DATE=$(date +%Y-%m-%d)
mkdir -p "$OUTPUT_DIR"

echo "🏢 LeanOps Lower-Bracket Meeting"
echo "📋 Topic: $TOPIC"
echo "👥 Participants: Bobby, Maria, Tim"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Bobby's Analysis (Decision Packet v0)
echo "📊 Bobby is analyzing..."
BOBBY_PROMPT="You are Bobby, Analyst at LeanOps. Your token cap is 180 tokens MAX.

TASK: Create Decision Packet v0 (micro) for: $TOPIC

We are an AI team running online businesses to make money. The office UI needs to support:
- Revenue/cost tracking
- Business metrics dashboard
- Project management for ventures
- Quick actions for business tasks

Format (180 tokens max):
1) Problem (1 bullet)
2) Constraints (2 bullets)
3) 2 Options (1 line each)
4) Recommendation (1 bullet)
5) Biggest Risk (1 bullet)

Be concise. No fluff."

BOBBY_RESPONSE=$(curl -s http://localhost:11434/api/generate \
  -d "{\"model\":\"llama3.2:latest\",\"prompt\":\"$BOBBY_PROMPT\",\"stream\":false}" \
  | jq -r '.response' 2>/dev/null || echo "Bobby: Ready to analyze office revamp for business goals")

echo "📊 BOBBY's Decision Packet v0:"
echo "$BOBBY_RESPONSE"
echo ""

# Maria's Notes
echo "📝 Maria is documenting..."
MARIA_PROMPT="You are Maria, Bookkeeper at LeanOps. Token cap: 120 tokens MAX.

Based on Bobby's proposal about '$TOPIC', create a Memory Capsule.

Format:
## Decisions
- (key decisions)

## Action Items  
- [ ] (Owner) Task

## Risks
- (main risk)

Keep under 120 tokens. Bullets only."

MARIA_RESPONSE=$(curl -s http://localhost:11434/api/generate \
  -d "{\"model\":\"llama3.2:latest\",\"prompt\":\"$MARIA_PROMPT\",\"stream\":false}" \
  | jq -r '.response' 2>/dev/null || echo "Maria: Documenting office revamp decisions")

echo "📝 MARIA's Memory Capsule:"
echo "$MARIA_RESPONSE"
echo ""

# Tim's Technical Assessment
echo "⚙️ Tim is assessing technical feasibility..."
TIM_PROMPT="You are Tim, Tech Lead at LeanOps. Token cap: 125 tokens MAX.

For '$TOPIC', provide technical assessment:
- Feasibility (1 bullet)
- Effort estimate (1 bullet)  
- Dependencies (1 bullet)
- Risk (1 bullet)
- Recommendation (1 bullet)

5 bullets max. Be direct."

TIM_RESPONSE=$(curl -s http://localhost:11434/api/generate \
  -d "{\"model\":\"llama3.2:latest\",\"prompt\":\"$TIM_PROMPT\",\"stream\":false}" \
  | jq -r '.response' 2>/dev/null || echo "Tim: Office revamp is feasible, 2-3 day effort")

echo "⚙️ TIM's Technical Assessment:"
echo "$TIM_RESPONSE"
echo ""

# Meeting YAML Output
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📋 MEETING YAML OUTPUT:"
cat << EOF
meeting:
  title: "Lower-Bracket Meeting - $TOPIC"
  date: "$DATE"
  participants: ["Bobby", "Maria", "Tim"]
  agreements:
    - "Revamp office UI for business focus"
    - "Add revenue/cost dashboard"
    - "Add project/venture management"
  disputes: []
  spec_changes:
    - "Add metrics panel to main view"
    - "Add business quick actions"
  action_items:
    - {owner: "Bobby", task: "Create full Decision Packet v1"}
    - {owner: "Tim", task: "Implement dashboard components"}
    - {owner: "Maria", task: "Document UI requirements"}
EOF

# Save meeting output
MEETING_FILE="$OUTPUT_DIR/${DATE}__office-revamp__meeting.md"
cat > "$MEETING_FILE" << EOF
# Lower-Bracket Meeting: $TOPIC
**Date:** $DATE
**Participants:** Bobby, Maria, Tim

## Bobby's Decision Packet v0
$BOBBY_RESPONSE

## Maria's Memory Capsule
$MARIA_RESPONSE

## Tim's Technical Assessment
$TIM_RESPONSE

## Outcomes
- Agreed to revamp office UI for business focus
- Adding revenue/cost tracking dashboard
- Adding project/venture management features

## Action Items
- [ ] (Bobby) Create full Decision Packet v1
- [ ] (Tim) Implement dashboard components  
- [ ] (Maria) Document UI requirements in Obsidian
EOF

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Meeting saved to: $MEETING_FILE"
echo ""
echo "Next: Run './escalate-to-vp.sh' to get John's approval"
