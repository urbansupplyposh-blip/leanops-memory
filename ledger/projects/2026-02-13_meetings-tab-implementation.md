# Meetings Tab + Autonomy - Implementation

**Date:** 2026-02-13 15:58
**Status:** ✅ IN PROGRESS
**Meeting:** #2

## Bobby's Meetings Tab Spec

### What to Show:
- Meeting name and description
- Attendees (names, roles)
- Date and time
- Location (if applicable)
- Duration
- Agenda items/notes

### Data Structure:
```javascript
{
  meetingId: "unique-id",
  title: "Meeting Name",
  attendees: ["bobby", "maria", "tim"],
  date: "2026-02-13",
  time: "15:00",
  duration: "30min",
  outcome: "approved/rejected",
  contributions: [...]
}
```

## Maria's Autonomy Policy Documentation

### Who Can Self-Approve:
- Bobby, Maria, Tim (Team Floor employees)
- Must be low-effort features only

### Conditions:
- Does NOT alter existing mechanics
- Is additive only (new features, not changes)
- Must be documented in Ledger after completion

### Still Requires Approval:
- Medium/large effort items
- Changes to existing features
- Anything touching core functionality
- Budget/spending decisions

## Tim's Implementation Changes

### Code Changes for Meetings Tab:
1. **Real-time Update Functionality** - WebSocket or polling for live updates
2. **Meeting State Management** - useState for meetings array
3. **Contribution Tracking** - Log who said what in each meeting

### Already Implemented:
- Meetings tab exists in current UI ✅
- History display working ✅
- Contributions shown ✅

### To Enhance:
- Add real-time polling from server
- Auto-refresh when new meetings occur

## John's Review
**Status:** APPROVED ✅

Both Meeting #1 and #2 tasks documented and in progress.
