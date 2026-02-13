# Tim's Site Monitor - Autonomous Maintenance

**Date:** 2026-02-13 16:25
**Status:** ✅ ACTIVE
**Type:** Autonomous (no approval needed)

## What It Does
Tim automatically monitors the LeanOps office website every 20 minutes:

1. **Checks local server** (localhost:8080)
   - If down → restarts Python HTTP server

2. **Checks tunnel** (leanops-office.loca.lt)
   - If down → restarts localtunnel

## Schedule
- Runs via cron: `*/20 * * * *` (every 20 minutes)
- Script: `scripts/tim-monitor.sh`
- Logs: `ledger/logs/tim-monitor.log`

## Autonomy Policy
This is a **low-effort maintenance task** that:
- Does NOT alter existing mechanics
- Is additive (monitoring/healing)
- Falls under Tim's autonomous authority

**No approval needed** for Tim to restart services.

## Manual Run
```bash
~/multi-agent-team/scripts/tim-monitor.sh
```

## Monitoring
Check logs:
```bash
tail -f ~/multi-agent-team/ledger/logs/tim-monitor.log
```
