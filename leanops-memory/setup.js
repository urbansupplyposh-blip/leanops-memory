const Database = require('better-sqlite3');
const path = require('path');

const DB_PATH = process.env.LEANOPS_MEMORY_DB || path.join(__dirname, 'memory.db');

const db = new Database(DB_PATH);

// Enable WAL mode for better performance
db.pragma('journal_mode = WAL');

// Create facts table with FTS5 for full-text search
db.exec(`
  CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    entity TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    source TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME,
    access_count INTEGER DEFAULT 0,
    last_accessed DATETIME
  );

  CREATE INDEX IF NOT EXISTS idx_facts_category ON facts(category);
  CREATE INDEX IF NOT EXISTS idx_facts_entity ON facts(entity);
  CREATE INDEX IF NOT EXISTS idx_facts_expires ON facts(expires_at);

  -- FTS5 virtual table for full-text search
  CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(
    entity, key, value, 
    content='facts', 
    content_rowid='id'
  );

  -- Triggers to keep FTS5 index in sync
  CREATE TRIGGER IF NOT EXISTS facts_ai AFTER INSERT ON facts BEGIN
    INSERT INTO facts_fts(rowid, entity, key, value) 
    VALUES (new.id, new.entity, new.key, new.value);
  END;

  CREATE TRIGGER IF NOT EXISTS facts_ad AFTER DELETE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, entity, key, value) 
    VALUES ('delete', old.id, old.entity, old.key, old.value);
  END;

  CREATE TRIGGER IF NOT EXISTS facts_au AFTER UPDATE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, entity, key, value) 
    VALUES ('delete', old.id, old.entity, old.key, old.value);
    INSERT INTO facts_fts(rowid, entity, key, value) 
    VALUES (new.id, new.entity, new.key, new.value);
  END;

  -- Decay classifications
  CREATE TABLE IF NOT EXISTS decay_tiers (
    tier TEXT PRIMARY KEY,
    ttl_days INTEGER
  );

  INSERT OR IGNORE INTO decay_tiers (tier, ttl_days) VALUES 
    ('permanent', NULL),
    ('stable', 90),
    ('active', 14),
    ('session', 1),
    ('checkpoint', 0.167); -- 4 hours
`);

console.log('✅ LeanOps Memory database initialized');
console.log(`📁 Location: ${DB_PATH}`);
console.log('');
console.log('Decay tiers:');
const tiers = db.prepare('SELECT * FROM decay_tiers').all();
tiers.forEach(t => {
  const ttl = t.ttl_days === null ? 'never' : `${t.ttl_days} days`;
  console.log(`  - ${t.tier}: ${ttl}`);
});

db.close();
