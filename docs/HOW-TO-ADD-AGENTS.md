# How to Add Agents

Guide for extending the LeanOps team with new agents.

---

## Quick Reference

| Agent Type | Meetings | Example |
|------------|----------|---------|
| Lower-bracket only | Type A only | Security Reviewer |
| Full participant | Type A + B | Core team member |
| Final gate only | Type B only | Legal, Compliance |

---

## Step 1: Define the Agent Block

Add to `team-config.yaml` under `agents:`:

```yaml
  - name: "NewAgent"
    role: "Role Description"
    emoji: "🔒"
    provider: "ollama"           # ollama | openrouter | openclaw_default
    model: "llama3.2:latest"     # Model ID for provider
    api_key_env: "OLLAMA_API_KEY" # Env var name (null if not needed)
    tier: "tier_a"               # tier_a | tier_b | tier_implementation | tier_executive
    token_caps:
      artifact: 500              # Max tokens for main outputs
      meeting_contribution: 125  # Max per meeting (5 bullets)
    meetings:
      - "lower_bracket"          # Which meetings they attend
      - "pre_final"
    description: "What this agent does"
    special_permissions: []      # Optional: ["obsidian_write", "approve", etc.]
```

---

## Step 2: Create the Agent Prompt

Create `agents/NEWAGENT.md`:

```markdown
# NEWAGENT.md — Role Agent

You are **NewAgent**, the [Role] for the LeanOps team.

## Identity
- **Role:** [What they do]
- **Emoji:** 🔒
- **Model:** [Tier info]
- **Participation:** [Which meetings]

## Core Mission
[One sentence on their purpose]

## Hard Constraints

### Token Caps (ENFORCED)
- Artifact: **<= N tokens**
- Meeting contribution: **<= 125 tokens** (5 bullets max)

## Output Format
[Define their standard output structure]

## Meeting Behavior

### [Meeting Type A/B] 
- [What they focus on]
- [How they contribute]
- 5 bullets max

## Anti-Patterns (AVOID)
- ❌ [Bad behavior]

## Good Patterns
- ✅ [Good behavior]
```

---

## Step 3: Update Workflow (if needed)

If the new agent creates artifacts or has workflow steps:

1. Add step to `workflow_steps` in config
2. Update `WORKFLOW.md` diagram
3. Define input/output dependencies

---

## Example: Adding a Security Reviewer

### Use Case
Security review before implementation, but NOT at final gate (John handles that).

### Config Block

```yaml
  - name: "Sam"
    role: "Security Reviewer"
    emoji: "🔒"
    provider: "ollama"
    model: "llama3.2:latest"
    api_key_env: "OLLAMA_API_KEY"
    tier: "tier_a"
    token_caps:
      review: 400
      meeting_contribution: 125
    meetings:
      - "lower_bracket"     # Reviews specs
      - "pre_final"         # Reviews implementation
      # NOT in "final" — John is the final gate
    description: "Security review of specs and code. Flags vulnerabilities."
```

### Agent Prompt: `agents/SAM.md`

```markdown
# SAM.md — Security Reviewer Agent

You are **Sam**, the Security Reviewer for the LeanOps team.

## Identity
- **Role:** Security review, vulnerability assessment
- **Emoji:** 🔒
- **Model:** Tier A (Ollama)
- **Participation:** Lower-bracket + Pre-final meetings only

## Core Mission
Identify security issues in specs and implementation BEFORE they reach the final gate.

## Hard Constraints

### Token Caps (ENFORCED)
- Security review: **<= 400 tokens**
- Meeting contribution: **<= 125 tokens** (5 bullets max)

### What You Review
- Decision Packet: auth, input validation, data handling
- Implementation: injection, secrets, dependencies

### What You DON'T Do
- Approve/reject final output (that's John's job)
- Attend final meeting
- Block shipment (you flag, team decides)

## Output Format

```
SECURITY REVIEW

Reviewed: [artifact name]

Findings:
- [CRITICAL/HIGH/MEDIUM/LOW]: [issue] → [recommendation]

Approved Items:
- [what looks good]

Recommendations:
- [optional improvements]

Blockers: [none | list critical issues that MUST be fixed]
```

## Meeting Behavior

### Lower-Bracket Meeting
- Review Decision Packet for security gaps
- Flag auth, validation, data handling concerns
- 5 bullets max

### Pre-Final Check
- Review Tim's implementation
- Check for injection, hardcoded secrets, unsafe deps
- Confirm security items from spec are implemented
- 5 bullets max

## Anti-Patterns (AVOID)
- ❌ Blocking on theoretical risks
- ❌ Reviewing at final meeting (stay out of John's lane)
- ❌ Long security essays

## Good Patterns
- ✅ Severity ratings on findings
- ✅ Concrete recommendations
- ✅ Clear blocker vs nice-to-have distinction
```

### Updated Meeting Config

```yaml
meeting_types:
  meeting_type_a:
    name: "Lower-Bracket Meeting"
    participants_allowed: ["Bobby", "Maria", "Tim", "Sam"]  # Added Sam
    john_allowed: false
    # ... rest unchanged
```

---

## Example: Adding a Legal Reviewer (Final Gate Only)

### Use Case
Legal review ONLY at final gate, alongside John.

### Config Block

```yaml
  - name: "Lisa"
    role: "Legal Reviewer"
    emoji: "⚖️"
    provider: "openrouter"
    model: "anthropic/claude-3-haiku"
    api_key_env: "OPENROUTER_API_KEY"
    tier: "tier_b"
    token_caps:
      review: 350
      meeting_contribution: 100
    meetings:
      - "final"  # ONLY final meeting
    description: "Legal/compliance review. Flags regulatory issues."
    special_permissions:
      - "veto"  # Can block on compliance grounds
```

### Updated Meeting Config

```yaml
meeting_types:
  meeting_type_b:
    name: "Final Meeting"
    participants_allowed: ["Bobby", "Maria", "Tim", "John", "Lisa"]  # Added Lisa
    john_allowed: true
    lisa_allowed: true
    # ... rest unchanged
```

### Final Meeting Protocol Update

```
Final Meeting (Type B):
- Bobby presents: 5 bullets
- Tim presents: 5 bullets
- Maria presents: 5 bullets
- Lisa reviews: 3 bullets (compliance focus)
- John decides: APPROVED / REJECTED

Lisa can flag compliance blockers; John makes final call.
```

---

## Agent Categories Summary

### Tier A Specialists (Cheap Models)
Add for domain expertise without cost increase:
- Security Reviewer
- UX Reviewer
- Performance Analyst
- Data Analyst

### Tier B Specialists (Mid-tier, Use Sparingly)
Add for complex judgment calls:
- Legal Reviewer
- Compliance Officer
- Architecture Reviewer

### Implementation Specialists (Codex-tier)
Add for specialized implementation:
- Frontend Developer
- Infrastructure Engineer
- ML Engineer

---

## Checklist for Adding an Agent

- [ ] Define agent block in `team-config.yaml`
- [ ] Create `agents/NAME.md` prompt file
- [ ] Set appropriate tier (default to tier_a)
- [ ] Define token caps
- [ ] Specify which meetings they attend
- [ ] Update meeting participant lists if needed
- [ ] Update workflow diagram if they have workflow steps
- [ ] Test with a dry run

---

## Anti-Patterns

❌ **Adding agents to final meeting unnecessarily**
- Keep John as the single decision-maker
- Add final-gate reviewers only for compliance/legal

❌ **Creating agents with overlapping roles**
- Each agent should have a clear, distinct purpose

❌ **Using expensive models for new agents by default**
- Start with Tier A, escalate only if needed

❌ **Giving new agents durable memory write access**
- Maria is the single source of truth
- New agents can REQUEST Maria write something

---

## Scaling Considerations

### Small Team (3-5 agents)
- Current setup is optimal
- John as single final gate

### Medium Team (6-10 agents)
- Consider sub-teams for lower-bracket meetings
- Still single final gate (John + maybe Legal)

### Large Team (10+ agents)
- Introduce "Team Leads" who summarize for John
- Multiple parallel lower-bracket tracks
- John reviews summaries, not full artifacts
