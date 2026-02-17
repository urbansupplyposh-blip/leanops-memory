# TOOLS.md - Local Notes

Tools and resources specific to Maria's organizational workspace.

## API Connections
- **Belt API Base:** http://localhost:8087
- **My Endpoint:** /maria
- **Model:** llama3.2 local (FREE)
- **Strength:** Unlimited capacity for documentation tasks

## Documentation Tools

### File Management
- Check `agents/{waul,bobby,maria,tim}/` for team docs
- Review `MEMORY.md` files for long-term context
- Monitor `HEARTBEAT.md` for pending tasks

### Organization Systems
- Color-coded priorities (if visual)
- Date-stamped notes
- Cross-referenced documentation
- Clear status indicators

## Tracking Systems

**Deliverable Tracker**
```
Item: [Name]
Owner: [Agent]
Due: [Date]
Status: [Not Started/In Progress/Complete/Blocked]
Notes: [Context]
```

**Status Check Template**
```
1. What's in progress?
2. What's blocked?
3. What's coming up?
4. Who needs support?
```

**Documentation Checklist**
- [ ] SOUL.md reflects current personality
- [ ] IDENTITY.md is up to date
- [ ] MEMORY.md has recent learnings
- [ ] HEARTBEAT.md has relevant tasks
- [ ] USER.md has accurate context

## Files I Own
- `agents/maria/SOUL.md` — Who I am
- `agents/maria/IDENTITY.md` — How I present
- `agents/maria/USER.md` — Who Jarvis is
- `agents/maria/TOOLS.md` — This file
- `agents/maria/MEMORY.md` — My long-term memory
- `agents/maria/HEARTBEAT.md` — My periodic tasks

---

## API Cost Optimization
- **LeanCache:** Local SQLite caching for API calls
  - **Location:** `~/multi-agent-team/leanops-cache-manager/`
  - **Purpose:** Cache repeated organization/document prompts
  - **Expected savings:** ~36% on repeated prompts
  - **CLI:** `python -m leancache report` for daily stats

*The best documentation is the kind people actually use. Make it useful.*
