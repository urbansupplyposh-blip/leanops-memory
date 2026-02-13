# Orchestrator Guide

How to run the LeanOps multi-agent system with OpenClaw.

---

## Architecture Options

### Option A: Manual Orchestration (Recommended to Start)
John (VP/main session) manually spawns agents and coordinates.

### Option B: Automated Pipeline
Script that runs the full workflow automatically.

---

## Option A: Manual Orchestration

John (your main OpenClaw session) acts as orchestrator.

### Workflow Commands

```bash
# Step 1: Spawn Bobby for Decision Packet
openclaw sessions spawn \
  --label "bobby-task-123" \
  --task "Read agents/BOBBY.md. Produce Decision Packet v1 for: [TASK DESCRIPTION]" \
  --model "ollama/llama3.2"

# Step 2: Lower-Bracket Meeting (simulated)
# Spawn each agent to review Bobby's output
openclaw sessions spawn \
  --label "maria-review-123" \
  --task "Read agents/MARIA.md. Review this Decision Packet and provide 5 bullets: [PASTE DP v1]"

openclaw sessions spawn \
  --label "tim-review-123" \
  --task "Read agents/TIM.md. Review feasibility of this Implementation Handoff: [PASTE HANDOFF]"

# Step 3: Bobby revises
openclaw sessions send \
  --label "bobby-task-123" \
  --message "Incorporate this feedback into Decision Packet v2: [FEEDBACK]"

# Step 4: Maria writes note
openclaw sessions spawn \
  --label "maria-note-123" \
  --task "Read agents/MARIA.md. Write Obsidian note for: [PASTE DP v2]"

# Step 5: Tim implements
openclaw sessions spawn \
  --label "tim-impl-123" \
  --task "Read agents/TIM.md. Implement from this handoff: [PASTE HANDOFF]" \
  --model "openrouter/openai/codex-5.2"

# Step 6-7: Pre-final check (similar to Step 2)

# Step 8: John reviews (happens in main session)
# You (John) review the artifacts and decide

# Step 9: CEO delivery (you write the brief)
```

### Checking on Agents

```bash
# List active sessions
openclaw sessions list

# Get history from a session
openclaw sessions history --label "bobby-task-123"

# Send follow-up
openclaw sessions send --label "bobby-task-123" --message "Clarify point 3"
```

---

## Option B: Automated Pipeline Script

For repeatable workflows, create a shell script:

```bash
#!/bin/bash
# leanops-run.sh — Automated LeanOps workflow

set -e

TASK_ID="${1:-$(date +%s)}"
TASK_DESC="$2"

if [ -z "$TASK_DESC" ]; then
  echo "Usage: ./leanops-run.sh [task-id] 'task description'"
  exit 1
fi

echo "🚀 Starting LeanOps workflow for task: $TASK_ID"
echo "📋 Task: $TASK_DESC"

# Step 1: Bobby produces Decision Packet v1
echo "📊 Step 1: Bobby analyzing..."
BOBBY_OUTPUT=$(openclaw sessions spawn \
  --label "bobby-$TASK_ID" \
  --task "You are Bobby. Read ~/multi-agent-team/agents/BOBBY.md for your instructions. Produce Decision Packet v1 for: $TASK_DESC" \
  --model "ollama/llama3.2" \
  --timeout 120 \
  2>&1)

echo "$BOBBY_OUTPUT"

# Extract the Decision Packet from Bobby's output
# (In practice, you'd parse this more carefully)

# Step 2: Lower-bracket meeting (simplified - parallel reviews)
echo "👥 Step 2: Lower-bracket review..."

# Maria's review
MARIA_REVIEW=$(openclaw sessions spawn \
  --label "maria-review-$TASK_ID" \
  --task "You are Maria. Review Bobby's Decision Packet and provide 5 bullets on what to capture. Focus on decisions, specs, and action items." \
  --model "ollama/llama3.2" \
  --timeout 60 \
  2>&1)

# Tim's review
TIM_REVIEW=$(openclaw sessions spawn \
  --label "tim-review-$TASK_ID" \
  --task "You are Tim. Review the Implementation Handoff section. Provide 5 bullets on feasibility, gaps, and technical concerns." \
  --model "ollama/llama3.2" \
  --timeout 60 \
  2>&1)

# Combine into meeting YAML
echo "📝 Compiling meeting output..."

# Step 3-5 would continue similarly...

echo "✅ Workflow initiated. Check sessions with: openclaw sessions list"
```

---

## Integration with OpenClaw Sessions

### Spawn Patterns

```typescript
// From main session (John), spawn sub-agents:

// Bobby (Tier A - cheap)
sessions_spawn({
  label: `bobby-${taskId}`,
  task: bobbyPrompt,
  model: "ollama/llama3.2",  // Or your configured Ollama model
  timeoutSeconds: 120
});

// Tim (Implementation tier)
sessions_spawn({
  label: `tim-${taskId}`,
  task: timPrompt,
  model: "openrouter/openai/codex-5.2",
  timeoutSeconds: 300  // Longer for implementation
});

// Maria (Tier A)
sessions_spawn({
  label: `maria-${taskId}`,
  task: mariaPrompt,
  model: "ollama/llama3.2",
  timeoutSeconds: 60
});
```

### Communication Pattern

```
Main Session (John)
    │
    ├── spawn → Bobby session
    │              ↓
    │         [produces DP v1]
    │              ↓
    ├── spawn → Maria session (review)
    ├── spawn → Tim session (review)
    │              ↓
    │         [meeting YAML compiled]
    │              ↓
    ├── send  → Bobby session
    │              ↓
    │         [produces DP v2]
    │              ↓
    ├── spawn → Maria session (note)
    ├── spawn → Tim session (implement)
    │              ↓
    │         [implementation ready]
    │              ↓
    └── John reviews → APPROVED/REJECTED
```

---

## Cron Integration

For recurring tasks, use OpenClaw cron:

```typescript
// Schedule daily standup summary
cron_add({
  job: {
    name: "daily-standup",
    schedule: { kind: "cron", expr: "0 9 * * *", tz: "America/New_York" },
    payload: {
      kind: "agentTurn",
      message: "Run LeanOps daily standup: check pending tasks, blocked items, and priorities."
    },
    sessionTarget: "isolated"
  }
});
```

---

## Tips

### Keep Context Small
- Don't pass full artifacts between agents
- Use artifact IDs and references
- Maria's notes are the source of truth

### Monitor Costs
- Track token usage per session
- John's usage should be ~10% of total
- If Tier A agents are escalating often, improve prompts

### Debug Failed Runs
```bash
# Check session history
openclaw sessions history --label "bobby-task-123" --include-tools

# Check if session is still active
openclaw sessions list --active
```

### Clean Up
```bash
# Sessions auto-cleanup, but you can force:
# (Check OpenClaw docs for session management)
```

---

## Example: Full Automated Run

```bash
# Set up
export OPENROUTER_API_KEY="your-key"

# Run workflow
./leanops-run.sh "api-ratelimit" "Implement rate limiting for public API. Must not break existing clients. Use Redis if available."

# Monitor
watch openclaw sessions list

# Check results
openclaw sessions history --label "bobby-api-ratelimit"
openclaw sessions history --label "tim-api-ratelimit"
```
