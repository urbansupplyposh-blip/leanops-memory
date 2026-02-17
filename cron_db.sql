-- Cron Jobs Database Schema for LeanOps Dashboard
-- Run this to initialize or migrate the database

-- Job Definitions Table
CREATE TABLE IF NOT EXISTS cron_jobs (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    schedule_expr TEXT NOT NULL,
    schedule_human TEXT,
    enabled BOOLEAN DEFAULT 1,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL,
    payload_type TEXT,
    delivery_channel TEXT,
    delivery_target TEXT,
    timeout_seconds INTEGER DEFAULT 60,
    description TEXT
);

-- Job Execution History Table
CREATE TABLE IF NOT EXISTS cron_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    scheduled_for INTEGER,
    started_at INTEGER NOT NULL,
    finished_at INTEGER,
    status TEXT NOT NULL, -- 'pending', 'running', 'success', 'error', 'timeout', 'cancelled'
    duration_ms INTEGER,
    error_code TEXT,
    error_message TEXT,
    output TEXT,
    deliveries_attempted INTEGER DEFAULT 0,
    deliveries_failed INTEGER DEFAULT 0,
    run_id TEXT UNIQUE, -- from openclaw gateway
    FOREIGN KEY (job_id) REFERENCES cron_jobs(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_runs_job_id ON cron_runs(job_id);
CREATE INDEX IF NOT EXISTS idx_runs_status ON cron_runs(status);
CREATE INDEX IF NOT EXISTS idx_runs_started_at ON cron_runs(started_at);
CREATE INDEX IF NOT EXISTS idx_jobs_agent ON cron_jobs(agent_id);

-- Initial seed data for the 9 existing jobs
INSERT OR IGNORE INTO cron_jobs (id, name, agent_id, schedule_expr, schedule_human, created_at, updated_at, payload_type, delivery_channel, delivery_target, timeout_seconds, description) VALUES
('bd3960e4-d80a-4dce-8377-49d8976ed2c3', 'Feature Briefing - 4:00 AM', 'tim', '0 4 * * *', 'Daily at 4:00 AM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
('d365d265-effd-4806-94e1-2377c3696987', 'Feature Briefing - 8:00 AM', 'tim', '0 8 * * *', 'Daily at 8:00 AM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
('8c842c05-833a-4851-a1ce-665d29d7921e', 'Feature Briefing - 12:00 PM', 'tim', '0 12 * * *', 'Daily at 12:00 PM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
('602c2031-47c6-4a24-b950-9b2894585c5', 'Feature Briefing - 4:00 PM', 'tim', '0 16 * * *', 'Daily at 4:00 PM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 180, 'Reddit research for memory/API efficiency features'),
('51481b14-639e-431e-87a2-4c77423bd7a2', 'Feature Briefing - 8:00 PM', 'tim', '0 20 * * *', 'Daily at 8:00 PM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 300, 'Reddit research for memory/API efficiency features'),
('7adf0aba-2f75-4c16-b2e6-abcdeed5730b', 'Feature Briefing - 12:00 AM', 'tim', '0 0 * * *', 'Daily at 12:00 AM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 300, 'Reddit research for memory/API efficiency features'),
('8a80573b-76e1-4e26-9a0f-84ecd78ddf35', 'Halftime Brief - 9:00 AM', 'waul', '0 9 * * *', 'Daily at 9:00 AM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 300, '12-hour summary with ClawCache cost report'),
('ab200b28-1dfc-4883-8d99-9214c7e5515f', 'Halftime Brief - 9:00 PM', 'waul', '0 21 * * *', 'Daily at 9:00 PM ET', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'imessage', '+16462499616', 300, '12-hour summary with ClawCache cost report'),
('69973da6-b71d-4c50-a4df-07fe64487f6d', 'Tim Model Check', 'tim', '*/30 * * * *', 'Every 30 minutes', strftime('%s','now'), strftime('%s','now'), 'agentTurn', 'none', NULL, 60, 'Verify Tim is running on correct Codex 5.2 model');

-- Seed historical runs for context (simulated data)
INSERT OR IGNORE INTO cron_runs (job_id, scheduled_for, started_at, finished_at, status, duration_ms, error_message, deliveries_attempted, deliveries_failed) 
SELECT 
    id as job_id,
    strftime('%s','now') - 86400 as scheduled_for,
    strftime('%s','now') - 86390 as started_at,
    strftime('%s','now') - 86100 as finished_at,
    'success' as status,
    290000 as duration_ms,
    NULL as error_message,
    1 as deliveries_attempted,
    0 as deliveries_failed
FROM cron_jobs;

-- Add error run for the 4PM job
INSERT OR IGNORE INTO cron_runs (job_id, scheduled_for, started_at, finished_at, status, duration_ms, error_code, error_message, deliveries_attempted, deliveries_failed)
SELECT 
    '602c2031-47c6-4a24-b950-9b2894585c5',
    strftime('%s','now') - 36000,
    strftime('%s','now') - 35990,
    strftime('%s','now') - 35740,
    'error',
    17521,
    'delivery_failed',
    'cron delivery target is missing',
    0,
    1;
