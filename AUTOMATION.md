# 🤖 LeanOps Automation Guide

**This is the complete automation reference for the team.**

---

## Quick Start

### One-Click Pipeline
```bash
cd ~/multi-agent-team
./scripts/run-pipeline.sh "Your task description"
```

This runs the FULL workflow automatically:
1. Bobby creates Decision Packet
2. Lower-Bracket Meeting (Bobby + Maria + Tim)
3. Bobby refines to v2
4. Maria creates Obsidian note
5. Tim implements
6. Pre-Final Meeting
7. Maria updates note
8. Waul reviews (saves John's API costs)
9. John approves/rejects
10. CEO Brief generated if approved

---

## Available Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `start.sh` | Start all services | `./start.sh` |
| `scripts/run-pipeline.sh` | Run full workflow | `./scripts/run-pipeline.sh "task"` |
| `scripts/orchestrate.py` | Python orchestrator | `python3 scripts/orchestrate.py "task"` |
| `scripts/talk-to-waul.sh` | Direct Waul chat | `./scripts/talk-to-waul.sh "message"` |

---

## Service Architecture

```
┌────────────────────────────────────────────────┐
│                  LeanOps HQ                     │
├────────────────────────────────────────────────┤
│  Port 8080 │ Office UI      │ Pixel art office │
│  Port 8086 │ API Server     │ Task management  │
│  Port 8087 │ Waul Brain     │ Manager actions  │
│  Port 8090 │ Sandbox        │ Venture hosting  │
│  Port 11434│ Ollama         │ Local models     │
└────────────────────────────────────────────────┘
```

### Start Everything
```bash
cd ~/multi-agent-team && ./start.sh
```

### Check Service Status
```bash
curl http://localhost:8086/api/tasks  # API
curl http://localhost:8087/status     # Waul
curl http://localhost:11434/api/tags  # Ollama
```

---

## Team Model Configuration

| Agent | Model | Provider | Token Cap |
|-------|-------|----------|-----------|
| Bobby | llama3.2:latest | Ollama (local) | 650 |
| Maria | llama3.2:latest | Ollama (local) | 350 |
| Waul | kimi-k2.5:cloud | Ollama (cloud) | 500 |
| Tim | gpt-4o (fallback: llama3.2) | OpenRouter | 450 (code unlimited) |
| John | Claude 4.6 | OpenClaw | 550 |

### Model Costs
- **Bobby/Maria**: FREE (local Ollama)
- **Waul**: ~$0.01/task (Kimi cloud)
- **Tim**: ~$0.02/task (OpenRouter)
- **John**: ~$0.05/task (Claude, only at final gate)

**Total per task: ~$0.08**

---

## Automated Workflows

### 1. Task Pipeline (orchestrate.py)
Fully automated BIBLE workflow.

```bash
python3 ~/multi-agent-team/scripts/orchestrate.py "Build a pricing page"
```

**Output locations:**
- Obsidian notes: `~/Obsidian/TeamVault/01_Projects/`
- Implementation: `~/multi-agent-team/implementations/`
- Pipeline results: `~/multi-agent-team/ledger/pipelines/`
- CEO briefs: `~/multi-agent-team/ledger/ceo_briefs/`

### 2. Direct Agent Communication

**Talk to Waul:**
```bash
./scripts/talk-to-waul.sh "What's the status on QuickPoll?"
```

**Via API:**
```bash
curl -X POST http://localhost:8087/waul \
  -H "Content-Type: application/json" \
  -d '{"instruction": "Create a new venture called TestApp"}'
```

### 3. Waul Actions
Waul can execute actions directly:
- `edit website` - Modify office UI
- `create venture <name>` - New venture folder
- `create page <name>` - New HTML page
- `have bobby <task>` - Delegate to Bobby
- `have maria <task>` - Delegate to Maria
- `have tim <task>` - Delegate to Tim
- `list ventures` - Show all ventures

---

## Cron Automation (OpenClaw)

### Waul's 30-Minute Brainstorm
Waul brainstorms venture ideas every 30 minutes.

**Set up via OpenClaw cron:**
```json
{
  "name": "waul-brainstorm",
  "schedule": {"kind": "every", "everyMs": 1800000},
  "payload": {"kind": "agentTurn", "message": "Brainstorm one new venture idea. Be specific."},
  "sessionTarget": "isolated"
}
```

### Daily Team Standup
```json
{
  "name": "daily-standup",
  "schedule": {"kind": "cron", "expr": "0 9 * * *", "tz": "America/New_York"},
  "payload": {"kind": "agentTurn", "message": "Run daily standup: check pending tasks, review yesterday's work, plan today."},
  "sessionTarget": "isolated"
}
```

---

## File Structure

```
~/multi-agent-team/
├── start.sh                 # Start all services
├── BIBLE.md                 # The law
├── AUTOMATION.md            # This file
├── scripts/
│   ├── orchestrate.py       # Full pipeline automation
│   ├── run-pipeline.sh      # One-click wrapper
│   └── talk-to-waul.sh      # Direct Waul chat
├── office/
│   ├── index.html           # Pixel art UI
│   └── config.json          # Agent configuration
├── server.py                # API server
├── waul-brain.py            # Waul's action layer
├── ledger/
│   ├── tasks/               # Task tracking
│   ├── projects/            # Project notes
│   ├── pipelines/           # Automation results
│   └── ceo_briefs/          # Approved briefs
├── implementations/         # Tim's code output
├── sandbox/
│   └── ventures/            # Live venture sites
└── agents/                  # Agent definitions
```

---

## Adding New Automation

### 1. New Script
Create in `scripts/`, make executable:
```bash
chmod +x scripts/your-script.sh
```

### 2. New Cron Job
Via OpenClaw or direct crontab:
```bash
# Every hour, check venture metrics
0 * * * * cd ~/multi-agent-team && python3 scripts/check-metrics.py
```

### 3. New Waul Action
Edit `waul-brain.py`, add to `parse_intent()` and `execute_action()`.

---

## Troubleshooting

### Ollama not responding
```bash
pkill ollama
ollama serve &
```

### Services not starting
```bash
./start.sh  # Kills old processes first
```

### Pipeline stuck
Check logs:
```bash
tail -f /tmp/leanops-api.log
tail -f /tmp/waul-brain.log
```

### Token limit exceeded
Adjust `TOKEN_CAPS` in `scripts/orchestrate.py`.

---

## Team Training Checklist

### Bobby (Analyst)
- [ ] Understand Decision Packet structure
- [ ] Know the token cap (650)
- [ ] Practice creating specs with YAML handoff
- [ ] Learn to incorporate meeting feedback

### Maria (Bookkeeper)
- [ ] Understand Obsidian note template
- [ ] Know the token cap (350)
- [ ] Learn artifact linking
- [ ] Practice Memory Capsule format (≤120 tokens)

### Tim (Tech Lead)
- [ ] Understand Implementation Handoff YAML
- [ ] Know code output locations
- [ ] Learn rollback planning
- [ ] Practice validation step documentation

### Waul (Manager)
- [ ] Master delegation commands
- [ ] Understand action parsing
- [ ] Know when to escalate to John
- [ ] Practice quality reviews

---

## Commands Reference

```bash
# Start everything
./start.sh

# Run a task through the pipeline
./scripts/run-pipeline.sh "Build feature X"

# Talk to Waul directly
./scripts/talk-to-waul.sh "Create venture called MyApp"

# Check services
curl http://localhost:8086/api/tasks
curl http://localhost:8087/status

# View recent pipelines
ls -la ledger/pipelines/

# View Tim's implementations
ls -la implementations/
```

---

*Last updated: 2026-02-14*
