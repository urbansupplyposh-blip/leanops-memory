# LeanOps Memory System

**SQLite-based structured memory for Waul** — Auto-extract facts from daily logs with full-text search.

## What Changed

**Before:**
- MEMORY.md = manual curation, gets stale
- Daily logs = wall of text, hard to search
- Research = lost when sessions restart
- Decisions = scattered, no tracking

**After:**
- ✅ Auto-extracts facts from daily logs
- ✅ Full-text search (instant, FREE)
- ✅ Decisions tracked permanently
- ✅ Research reusable across sessions
- ✅ Token-efficient injection (only relevant facts)

## Tech Stack (Modified - Zero API Cost)

| Component | Original | Ours | Cost |
|-----------|----------|------|------|
| Structured storage | SQLite + FTS5 | ✅ SQLite + FTS5 | FREE |
| Semantic search | LanceDB + OpenAI embeddings | ❌ **Removed** | - |
| Decay system | 5 tiers | ✅ 5 tiers | FREE |
| Daily scanning | Python CLI | ✅ Node.js | FREE |

**Total API cost: $0** (vs ~$0.01-0.02 per query with embeddings)

## How It Works

### 1. Daily Log Scanning
```bash
npm run extract -- --days 7
```

Auto-extracts patterns from memory files:
- `**Tim:** Model locked to openai/gpt-5.2-codex` → fact: Tim.model = gpt-5.2-codex
- `"Decided to use SQLite because it's free"` → decision: SQLite.rationale = "it's free"
- `"Cost per task: $0.08"` → financial: cost.task = $0.08

### 2. Structured Storage
```javascript
const mem = new LeanOpsMemory();

// Add with auto-expiry
mem.addFact('model', 'Tim', 'primary', 'openai/gpt-5.2-codex', { tier: 'permanent' });
mem.addFact('research', 'feature', 'hybrid-memory', 'approved', { tier: 'stable' });

// Search
const results = mem.search('Tim model');
// Returns: [{ entity: 'Tim', key: 'primary', value: 'openai/gpt-5.2-codex' }]
```

### 3. Decay Tiers

| Tier | TTL | Example |
|------|-----|---------|
| permanent | never | Model assignments, key decisions |
| stable | 90 days | Project details, relationships |
| active | 14 days | Current tasks, research |
| session | 1 day | Debugging context |
| checkpoint | 4 hours | Pre-flight saves |

### 4. Auto-Refresh on Access
Stable facts refresh TTL when accessed. Important stuff stays alive, temp stuff expires automatically.

## Installation

```bash
cd ~/multi-agent-team/leanops-memory
npm install
npm run setup
```

## Usage

### CLI
```bash
# Add a fact
node index.js add model Tim primary openai/gpt-5.2-codex permanent

# Search
node index.js search "SQLite memory"

# View stats
node index.js stats

# Clean up expired
node index.js cleanup
```

### Programmatic
```javascript
const LeanOpsMemory = require('./index');
const mem = new LeanOpsMemory();

// Store research
mem.addFact('research', 'r/openclaw', 'hybrid-memory', 'approved for lean implementation', {
  tier: 'active',
  source: '2026-02-17_12pm_brief.md'
});

// Store decision
mem.addFact('decision', 'memory-system', 'approach', 'sqlite-only-no-lancedb', {
  tier: 'permanent',
  source: 'CEO approval'
});

// Retrieve for context injection
const relevant = mem.search(process.argv[2] || 'memory');
relevant.forEach(f => console.log(`${f.entity}: ${f.value}`));

mem.close();
```

## Integration with Waul

Add to Waul's tools (TOOLS.md):
```markdown
## LeanOps Memory

**Setup:** `cd ~/multi-agent-team/leanops-memory && npm install`

**Query memory before decisions:**
```javascript
const mem = new LeanOpsMemory();
const prior = mem.search("Tim model cost");
// Include prior research in context
```

**Extract from daily logs (cron):**
```bash
0 * * * * cd ~/multi-agent-team/leanops-memory && node extract.js --days 1
```
```

## Database Schema

```sql
facts:
  - id (INTEGER PRIMARY KEY)
  - category (TEXT) -- model, research, decision, financial, etc.
  - entity (TEXT)   -- Tim, Maria, feature-name, etc.
  - key (TEXT)      -- primary, cost, rationale, etc.
  - value (TEXT)    -- the actual data
  - source (TEXT)   -- which file it came from
  - created_at (DATETIME)
  - expires_at (DATETIME) -- NULL = permanent
  - access_count (INTEGER)
  - last_accessed (DATETIME)

facts_fts (VIRTUAL TABLE):
  - Full-text search index on entity, key, value
  - BM25 ranking for relevance
```

## File Location

- **Database:** `~/multi-agent-team/leanops-memory/memory.db`
- **Code:** `~/multi-agent-team/leanops-memory/`
- **Logs scanned:** `~/.openclaw/workspace/memory/`

## Effects on Our System

| Aspect | Before | After |
|--------|--------|-------|
| Research retention | Lost on Session restart | ✅ Persistent, searchable |
| Decision tracking | Scattered in MEMORY.md | ✅ Structured, queryable |
| Cost knowledge | Approximate | ✅ Exact per-feature costs |
| Daily log utility | Wall of text | ✅ Auto-extracted facts |
| Context injection | Entire MEMORY.md | ✅ Only relevant facts |
| Token efficiency | Fixed cost | ✅ Scales with relevance |

---

*Modified implementation: SQLite-only, zero API cost*
