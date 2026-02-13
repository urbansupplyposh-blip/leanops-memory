# Obsidian Note Templates

## Main Task Note (350 tokens max)

Filename: `YYYY-MM-DD__{task-slug}__{status}.md`

```markdown
---
title: "{TASK_TITLE}"
date: "{YYYY-MM-DD}"
status: "{draft|in_review|approved|rejected|shipped}"
owners: ["Bobby","Maria","Tim","John","Don"]
tags: ["openclaw","ops","multi-agent"]
---

## Key Interfaces / Specs
- [interface bullet]
- [spec bullet]

## Summary
- [2-3 bullets max describing what this is]

## Decisions
- Decision 1: [what + why]
- Decision 2: [what + why]

## Action Items
- [ ] (Bobby) Task description
- [ ] (Tim) Task description
- [x] (Maria) Completed task

## Risks / Open Questions
- Risk: [description]
- Open: [question]

## Artifacts / Links
- Decision Packet v2: [[01_Projects/decision-packet-v2]]
- Implementation: [[04_Tech/implementation-code]]
- Config: [[04_Tech/config-file]]

## Meeting Capsules
- Lower-bracket: [[06_Meetings/YYYY-MM-DD__task-slug__meeting-lb]]
- Pre-final: [[06_Meetings/YYYY-MM-DD__task-slug__meeting-pf]]
- Final (VP): [[06_Meetings/YYYY-MM-DD__task-slug__meeting-final]]
```

---

## Meeting Capsule Note (120 tokens max)

Filename: `YYYY-MM-DD__{task-slug}__meeting-{lb|pf|final}.md`

```markdown
---
title: "{MEETING_TITLE}"
date: "{YYYY-MM-DD}"
type: "meeting"
participants: ["Bobby","Maria","Tim"]
tags: ["meeting","openclaw"]
---

## Outcomes
- [outcome bullet]
- [outcome bullet]

## Changes Requested
- [change bullet]

## Action Items
- [ ] (Owner) Task
```

---

## Memory Capsule (Inline — 120 tokens max)

For context that must persist but doesn't fit the main structure:

```markdown
> **Memory Capsule: {topic}**
> - Key fact 1
> - Key fact 2
> - Key fact 3
> - Ref: [[artifact-link]]
```

---

## Folder Mapping

| Folder | Purpose |
|--------|---------|
| `00_Inbox/` | New, unsorted |
| `01_Projects/` | Active work |
| `02_Operations/` | Procedures |
| `04_Tech/` | Technical specs |
| `05_Decisions/` | Decision records |
| `06_Meetings/` | Meeting capsules |

---

## Status Values

- `draft` — Work in progress
- `in_review` — Awaiting approval
- `approved` — John approved
- `rejected` — John rejected, needs rework
- `shipped` — Delivered to Don
