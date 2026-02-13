# LeanOps Workflow

## Overview

```
Don (CEO) → Intake
    ↓
Bobby → Decision Packet v0/v1
    ↓
[Lower-Bracket Meeting: Bobby + Maria + Tim]
    ↓
Bobby → Decision Packet v2
    ↓
Maria → Obsidian Note
    ↓
Tim → Implementation
    ↓
[Pre-Final Meeting: Bobby + Maria + Tim]
    ↓
Maria → Note Update
    ↓
[FINAL Meeting: Bobby + Maria + Tim + John]
    ↓
John → APPROVED / REJECTED
    ↓
Don (CEO) ← CEO Brief (if approved)
```

## Step-by-Step

### Step 0: Intake (Don → Team)
**Participant:** Don (human)

Don provides:
- Goal
- Constraints
- Desired deliverable format
- Priority/deadline

---

### Step 0.5: Fast Path (Optional)
**Participant:** Bobby  
**Token cap:** 180

Bobby produces **Decision Packet v0 (micro)** if task is simple enough.

If v0 is sufficient → skip to Lower-Bracket Meeting.

---

### Step 1: Decision Packet v1
**Participant:** Bobby  
**Token cap:** 650

Full analysis with:
1. Problem
2. Constraints
3. Assumptions
4. Findings
5. Options (2-3)
6. Recommendation
7. Risks + Mitigations
8. Implementation Handoff (YAML)
9. Questions for team

---

### Step 2: Lower-Bracket Meeting (Type A)
**Participants:** Bobby, Maria, Tim  
**Token cap:** 250 total

**Rules:**
- Each speaks once per round
- Max 5 bullets each
- Output: VALID YAML only

**Output format:**
```yaml
meeting:
  title: "Lower-Bracket Meeting v1"
  agreements:
    - "[agreement]"
  disputes:
    - issue: "[issue]"
      resolution: "[resolution]"
  spec_changes:
    - "[change]"
  action_items:
    - owner: "[name]"
      task: "[task]"
```

---

### Step 3: Decision Packet v2
**Participant:** Bobby  
**Token cap:** 650

Incorporate meeting feedback. Same structure as v1.

---

### Step 4: Obsidian Note
**Participant:** Maria  
**Token cap:** 350

Capture durable outcomes from:
- Decision Packet v2
- Meeting YAML

---

### Step 5: Implementation
**Participant:** Tim  
**Token cap:** 450 (non-code), code can exceed

Tim uses ONLY:
- Decision Packet v2 → Implementation Handoff
- Maria's Obsidian note

**Output:**
- Implementation plan (bullets)
- Code/config/scripts
- How to run
- Validation steps
- Rollback plan

---

### Step 6: Pre-Final Meeting (Type A)
**Participants:** Bobby, Maria, Tim  
**Token cap:** 250 total

Ensure package is coherent before John sees it.

**Output format:**
```yaml
meeting:
  title: "Pre-Final Check"
  ready:
    - "[what's ready]"
  gaps:
    - "[any gaps]"
  polish:
    - "[polish items]"
  action_items:
    - owner: "[name]"
      task: "[task]"
```

---

### Step 7: Note Update
**Participant:** Maria  
**Token cap:** 350

Add to Obsidian note:
- Artifact links/paths
- Run/validation summary

---

### Step 8: Final Meeting (Type B) + VP Gate
**Participants:** Bobby, Maria, Tim, **John**  
**Token cap:** 550 (John's decision)

**John receives:**
- Decision Packet v2
- Maria's note (latest)
- Tim's deliverable
- Pre-Final Check YAML

**Meeting format:**
- Bobby presents: 5 bullets max
- Tim presents: 5 bullets max
- Maria presents: 5 bullets max
- John decides: APPROVED or REJECTED

**John constraints:**
- Reviews ONLY final artifacts
- Must not request full history
- If context missing → REJECT with Memory Capsule request

---

### Step 9: CEO Delivery
**Condition:** John APPROVED  
**Recipient:** Don  
**Token cap:** 300

**CEO Brief contains:**
- Executive summary
- What's ready now
- What needs Don's decision (if anything)
- Next steps + owners

---

## Meeting Types Summary

| Type | Name | Participants | John? | Token Cap |
|------|------|--------------|-------|-----------|
| A | Lower-Bracket | Bobby, Maria, Tim | ❌ | 250 |
| A | Pre-Final | Bobby, Maria, Tim | ❌ | 250 |
| B | Final | Bobby, Maria, Tim, John | ✅ | 550 |

---

## Context Budget Rule

At any step, agents may reference ONLY:
- Last 2 artifacts
- Maria's latest note

**Never paste full prior artifacts.** Use artifact IDs/links.

---

## Escalation Flow

```
Tier A fails
    ↓
Agent documents:
  - What failed
  - What's needed from Tier B
  - Max token budget
    ↓
Escalation approved (once per agent per task)
    ↓
Tier B output MUST end with:
  "What we learned" (5 bullets max)
```
