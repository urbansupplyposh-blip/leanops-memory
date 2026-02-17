#!/bin/bash
# Add 4-hour briefing cron jobs

cd /Users/jarvis/multi-agent-team

echo "Adding 4-hour briefing cron jobs..."

# 12:00 AM
openclaw cron add \
  --name "4-Hour Briefing - 12:00 AM" \
  --cron "0 0 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 12:00 AM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

# 4:00 AM
openclaw cron add \
  --name "4-Hour Briefing - 4:00 AM" \
  --cron "0 4 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 4:00 AM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

# 8:00 AM
openclaw cron add \
  --name "4-Hour Briefing - 8:00 AM" \
  --cron "0 8 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 8:00 AM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

# 12:00 PM
openclaw cron add \
  --name "4-Hour Briefing - 12:00 PM" \
  --cron "0 12 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 12:00 PM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

# 4:00 PM
openclaw cron add \
  --name "4-Hour Briefing - 4:00 PM" \
  --cron "0 16 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 4:00 PM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

# 8:00 PM
openclaw cron add \
  --name "4-Hour Briefing - 8:00 PM" \
  --cron "0 20 * * *" \
  --tz America/New_York \
  --agent waul \
  --session isolated \
  --message "4-HOUR BRIEFING — 8:00 PM EST. Generate CEO briefing covering last 4 hours. Check memory files, sessions, cron runs. Compile activity summary, tasks completed, issues, cost summary. Save to Obsidian and send iMessage summary to +16462499616." \
  --to +16462499616 \
  --timeout-seconds 120 \
  --announce

echo "All 6 briefing cron jobs added!"
echo ""
echo "Current cron jobs:"
openclaw cron list
