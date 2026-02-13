# Meeting YAML Templates

## Lower-Bracket Meeting (Type A)

```yaml
meeting:
  title: "Lower-Bracket Meeting v1"
  date: "YYYY-MM-DD"
  participants: ["Bobby", "Maria", "Tim"]
  
  agreements:
    - "Agreed on X approach"
    - "Confirmed Y constraint"
  
  disputes:
    - issue: "Disagreement on Z"
      resolution: "Resolved by choosing A because B"
  
  spec_changes:
    - "Added validation step for edge case"
    - "Clarified output format"
  
  action_items:
    - owner: "Bobby"
      task: "Update Decision Packet with spec changes"
    - owner: "Tim"
      task: "Confirm feasibility of new constraint"
```

---

## Pre-Final Check (Type A)

```yaml
meeting:
  title: "Pre-Final Check"
  date: "YYYY-MM-DD"
  participants: ["Bobby", "Maria", "Tim"]
  
  ready:
    - "Implementation complete and tested"
    - "Documentation updated"
    - "All acceptance criteria met"
  
  gaps:
    - "None identified"  # Or list specific gaps
  
  polish:
    - "Could add example output to docs"
    - "Consider edge case X in future iteration"
  
  action_items:
    - owner: "Maria"
      task: "Add artifact links to note"
    - owner: "Bobby"
      task: "Prepare 5-bullet summary for John"
```

---

## Token Budget Reminder

- Total meeting output: **<= 250 tokens**
- Each participant contribution: **<= 125 tokens** (5 bullets)
- Output must be **VALID YAML only** — no extra prose
