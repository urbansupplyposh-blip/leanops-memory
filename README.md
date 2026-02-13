# LeanOps: Multi-Agent Team System for OpenClaw

A cost-optimized, memory-minimal multi-agent team system.

## Design Principles

1. **Minimal Memory Bloat** — Short context, durable notes only
2. **Low API Cost** — Cheap models by default, expensive only when necessary
3. **Clear Accountability** — One agent (Maria) writes memory, one agent (John) approves

## Team Structure

| Agent | Role | Model | Meetings |
|-------|------|-------|----------|
| Bobby 📊 | Analyst/Writer | Ollama (Tier A) | All |
| Maria 📝 | Bookkeeper | Ollama (Tier A) | All |
| Tim ⚙️ | Tech/Implementation | Codex 5.2 | All |
| John 🫡 | VP (Final Gate) | Claude 4.6 | **Final only** |
| Don 👔 | CEO | Human | Receives output |

## Cost Structure

```
Lower-Bracket Work (Bobby, Maria, Tim meetings):
  → Ollama (free/local) or cheap OpenRouter models
  
Implementation (Tim):
  → Codex 5.2 via OpenRouter
  
Final Approval (John):
  → Claude 4.6 via OpenClaw default
  → ONLY called at final meeting
```

## Workflow Overview

```
Don → Intake
  ↓
Bobby → Decision Packet v1 (cheap model)
  ↓
[Meeting A: Bobby + Maria + Tim]
  ↓
Bobby → Decision Packet v2
  ↓
Maria → Obsidian Note
  ↓
Tim → Implementation
  ↓
[Meeting A: Pre-Final Check]
  ↓
[Meeting B: Final + John] → APPROVED/REJECTED
  ↓
Don ← CEO Brief
```

## Directory Structure

```
multi-agent-team/
├── README.md                 # This file
├── team-config.yaml          # Central configuration
├── agents/
│   ├── BOBBY.md              # Analyst prompt
│   ├── MARIA.md              # Bookkeeper prompt
│   ├── TIM.md                # Tech prompt
│   └── JOHN.md               # VP prompt
├── workflows/
│   └── WORKFLOW.md           # Full workflow documentation
├── templates/
│   ├── decision-packet.md    # Decision Packet templates
│   ├── meeting-yaml.md       # Meeting output templates
│   └── obsidian-note.md      # Obsidian note templates
├── examples/
│   └── EXAMPLE-RUN.md        # Full example workflow run
└── docs/
    └── HOW-TO-ADD-AGENTS.md  # Guide to extending the team
```

## Quick Start

### 1. Set Environment Variables

```bash
# Required for Tim (OpenRouter)
export OPENROUTER_API_KEY="your-openrouter-key"

# Optional for Ollama (usually not needed for local)
export OLLAMA_API_KEY=""
```

### 2. Configure Ollama Models

```bash
# Pull models for Bobby and Maria
ollama pull llama3.2:latest
# Or use mistral, qwen2.5, etc.
```

### 3. Update Config

Edit `team-config.yaml`:
- Set your Obsidian vault path
- Adjust model names if using different Ollama models
- Configure token caps if needed

### 4. Run Workflow

Use OpenClaw's session spawn to run agents:

```bash
# Example: Spawn Bobby for analysis
openclaw spawn --agent bobby --task "Analyze: [your task]"
```

## Token Budgets

| Output Type | Max Tokens |
|-------------|------------|
| Decision Packet v0 | 180 |
| Decision Packet v1/v2 | 650 |
| Obsidian Note | 350 |
| Memory Capsule | 120 |
| Meeting Summary | 250 |
| VP Decision | 550 |
| CEO Brief | 300 |

## Memory Rules

- **Maria is the ONLY durable memory writer**
- **Context budget:** Last 2 artifacts + Maria's latest note
- **Never paste full artifacts** — use references/links
- **Memory Capsules:** Max 120 tokens for essential context

## Escalation Policy

1. Default to Tier A (cheap models)
2. Escalation requires justification:
   - What failed at cheaper tier
   - What's needed from higher tier
   - Max token budget
3. One escalation per agent per task
4. Tier B output must end with "What we learned" (5 bullets)

## Meeting Types

### Type A (Lower-Bracket)
- Participants: Bobby, Maria, Tim
- John: ❌ NOT invited
- Token cap: 250 total
- Output: YAML only

### Type B (Final)
- Participants: Bobby, Maria, Tim, John
- John: ✅ Required
- Token cap: 550 (John's decision)
- Output: APPROVED or REJECTED

## Security

⚠️ **Never put API keys in:**
- Prompts
- Config files committed to git
- Logs
- Agent outputs

✅ **Always use:**
- Environment variables
- Secret managers
- Runtime injection

## Extending the Team

See `docs/HOW-TO-ADD-AGENTS.md` for:
- Adding specialists (Security, Legal, etc.)
- Meeting participation rules
- Tier assignment guidelines

## License

MIT
