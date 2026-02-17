const Database = require('better-sqlite3');
const path = require('path');

const DB_PATH = process.env.LEANOPS_MEMORY_DB || path.join(__dirname, 'memory.db');

class LeanOpsMemory {
  constructor() {
    this.db = new Database(DB_PATH);
    this.db.pragma('journal_mode = WAL');
  }

  // Add a fact with auto-classified decay tier
  addFact(category, entity, key, value, options = {}) {
    const { source = null, tier = 'stable' } = options;
    
    // Calculate expiration based on tier
    const tierInfo = this.db.prepare('SELECT ttl_days FROM decay_tiers WHERE tier = ?').get(tier);
    let expiresAt = null;
    if (tierInfo && tierInfo.ttl_days) {
      expiresAt = new Date();
      expiresAt.setDate(expiresAt.getDate() + tierInfo.ttl_days);
    }

    const stmt = this.db.prepare(`
      INSERT INTO facts (category, entity, key, value, source, expires_at)
      VALUES (?, ?, ?, ?, ?, ?)
    `);
    
    const result = stmt.run(category, entity, key, value, source, expiresAt?.toISOString() || null);
    return result.lastInsertRowid;
  }

  // Search facts with FTS5
  search(query, limit = 5) {
    const stmt = this.db.prepare(`
      SELECT f.*, rank
      FROM facts f
      JOIN facts_fts fts ON f.id = fts.rowid
      WHERE facts_fts MATCH ?
      AND (f.expires_at IS NULL OR f.expires_at > datetime('now'))
      ORDER BY rank
      LIMIT ?
    `);
    return stmt.all(query, limit);
  }

  // Get facts by entity
  getByEntity(entity) {
    const stmt = this.db.prepare(`
      SELECT * FROM facts 
      WHERE entity = ? 
      AND (expires_at IS NULL OR expires_at > datetime('now'))
      ORDER BY created_at DESC
    `);
    return stmt.all(entity);
  }

  // Get facts by category
  getByCategory(category) {
    const stmt = this.db.prepare(`
      SELECT * FROM facts 
      WHERE category = ? 
      AND (expires_at IS NULL OR expires_at > datetime('now'))
      ORDER BY created_at DESC
    `);
    return stmt.all(category);
  }

  // Access a fact (refreshes TTL for stable/active tiers)
  accessFact(id) {
    const stmt = this.db.prepare(`
      UPDATE facts 
      SET access_count = access_count + 1,
          last_accessed = datetime('now')
      WHERE id = ?
      RETURNING *
    `);
    return stmt.get(id);
  }

  // Extract decision from text and store as permanent fact
  extractDecision(text, source = null) {
    // Pattern: "We decided to use X because Y"
    const decisionMatch = text.match(/decided to use (\w+) because (.+?)(?:\.|$)/i);
    if (decisionMatch) {
      return this.addFact('decision', `decision: ${decisionMatch[1]}`, 'rationale', decisionMatch[2], {
        source,
        tier: 'permanent'
      });
    }

    // Pattern: "Chose X over Y for Z"
    const choseMatch = text.match(/chose (\w+) over (\w+) for (.+?)(?:\.|$)/i);
    if (choseMatch) {
      return this.addFact('decision', `${choseMatch[1]} vs ${choseMatch[2]}`, 'reason', choseMatch[3], {
        source,
        tier: 'permanent'
      });
    }

    return null;
  }

  // Clean up expired facts
  cleanup() {
    const stmt = this.db.prepare(`
      DELETE FROM facts 
      WHERE expires_at IS NOT NULL 
      AND expires_at < datetime('now')
    `);
    const result = stmt.run();
    return result.changes;
  }

  // Get stats
  stats() {
    const total = this.db.prepare('SELECT COUNT(*) as count FROM facts').get();
    const expired = this.db.prepare(`
      SELECT COUNT(*) as count FROM facts 
      WHERE expires_at IS NOT NULL AND expires_at < datetime('now')
    `).get();
    const byTier = this.db.prepare(`
      SELECT 
        CASE 
          WHEN expires_at IS NULL THEN 'permanent'
          WHEN julianday(expires_at) - julianday('now') > 80 THEN 'stable'
          WHEN julianday(expires_at) - julianday('now') > 10 THEN 'active'
          ELSE 'session/checkpoint'
        END as tier,
        COUNT(*) as count
      FROM facts
      GROUP BY tier
    `).all();

    return {
      total: total.count,
      expired: expired.count,
      active: total.count - expired.count,
      byTier
    };
  }

  close() {
    this.db.close();
  }
}

module.exports = LeanOpsMemory;

// CLI usage
if (require.main === module) {
  const mem = new LeanOpsMemory();
  
  const command = process.argv[2];
  const args = process.argv.slice(3);

  switch (command) {
    case 'add':
      if (args.length < 4) {
        console.log('Usage: node index.js add <category> <entity> <key> <value> [tier]');
        process.exit(1);
      }
      const [cat, ent, key, val, tier = 'stable'] = args;
      const id = mem.addFact(cat, ent, key, val, { tier });
      console.log(`✅ Added fact #${id}`);
      break;

    case 'search':
      if (!args[0]) {
        console.log('Usage: node index.js search <query>');
        process.exit(1);
      }
      const results = mem.search(args.join(' '));
      console.log(`Found ${results.length} results:`);
      results.forEach(r => {
        console.log(`  [${r.category}] ${r.entity}.${r.key} = ${r.value}`);
      });
      break;

    case 'stats':
      const stats = mem.stats();
      console.log('Memory Stats:');
      console.log(`  Total facts: ${stats.total}`);
      console.log(`  Active: ${stats.active}`);
      console.log(`  Expired: ${stats.expired}`);
      console.log('  By tier:');
      stats.byTier.forEach(t => console.log(`    - ${t.tier}: ${t.count}`));
      break;

    case 'cleanup':
      const cleaned = mem.cleanup();
      console.log(`🗑️  Cleaned up ${cleaned} expired facts`);
      break;

    default:
      console.log('LeanOps Memory CLI');
      console.log('Commands:');
      console.log('  add <category> <entity> <key> <value> [tier]  - Add a fact');
      console.log('  search <query>                               - Search facts');
      console.log('  stats                                        - Show stats');
      console.log('  cleanup                                      - Remove expired facts');
  }

  mem.close();
}
