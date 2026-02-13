# Decision Packet Template

## v0 (Micro — 180 tokens max)

```
DECISION PACKET v0

- Problem: [1 bullet]
- Constraints: [2 bullets max]
- Option A: [1 bullet]
- Option B: [1 bullet]
- Recommendation: [1 bullet]
- Biggest Risk: [1 bullet]
```

---

## v1/v2 (Full — 650 tokens max)

```
DECISION PACKET v{N}

1) Problem
- [1-2 bullets]

2) Constraints
- [bullet]
- [bullet]

3) Assumptions
- [bullet]
- [bullet]

4) Findings
- [bullet; cite source if any]
- [bullet]

5) Options

Option A: [Name]
- Description: [what it is]
- Pros: [bullets]
- Cons: [bullets]
- Cost/Effort: [estimate]

Option B: [Name]
- Description: [what it is]
- Pros: [bullets]
- Cons: [bullets]
- Cost/Effort: [estimate]

Option C (if needed): [Name]
- Description: [what it is]
- Pros: [bullets]
- Cons: [bullets]
- Cost/Effort: [estimate]

6) Recommendation
- [bullet]
- [bullet]

7) Risks + Mitigations
- Risk: [description] → Mitigation: [action]
- Risk: [description] → Mitigation: [action]

8) Implementation Handoff
```yaml
handoff:
  task: "[clear task description]"
  inputs:
    - "[input 1]"
    - "[input 2]"
  outputs:
    - "[output 1]"
    - "[output 2]"
  interfaces:
    - "[interface spec]"
  acceptance_criteria:
    - "[criterion 1]"
    - "[criterion 2]"
  constraints:
    - "[constraint]"
```

9) Questions for Team
- [targeted question with options if possible]
- [targeted question]
```
