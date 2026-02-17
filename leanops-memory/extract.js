const fs = require('fs');
const path = require('path');
const LeanOpsMemory = require('./index');

const MEMORY_DIR = process.env.LEANOPS_MEMORY_DIR || path.join(__dirname, '../../.openclaw/workspace/memory');

const mem = new LeanOpsMemory();

// Extract patterns from text
function extractFacts(text, source) {
  const facts = [];
  
  // Pattern: "- **[Name]:** Value" (common in daily logs)
  const dashMatch = text.matchAll(/^-\s*\*\*(.+?)\*\*\s*:\s*(.+?)$/gm);
  for (const match of dashMatch) {
    facts.push({
      category: 'daily_log',
      entity: match[1].trim(),
      key: 'content',
      value: match[2].trim(),
      tier: 'active'
    });
  }

  // Pattern: "We decided to use X because Y"
  const decisionMatch = text.match(/decided to use (\w+) because (.+?)(?:\.|$|\n)/i);
  if (decisionMatch) {
    facts.push({
      category: 'decision',
      entity: 'decision:' + decisionMatch[1].trim(),
      key: 'rationale',
      value: decisionMatch[2].trim(),
      tier: 'permanent'
    });
  }

  // Pattern: "Chose X over Y"
  const choseMatch = text.match(/chose (\w+) over (\w+)(?: for (.+?))?(?:\.|$|\n)/i);
  if (choseMatch) {
    facts.push({
      category: 'decision',
      entity: `${choseMatch[1].trim()} vs ${choseMatch[2].trim()}`,
      key: 'reason',
      value: choseMatch[3]?.trim() || 'preference',
      tier: 'permanent'
    });
  }

  // Pattern: "Cost: $X" or "Price: $X"
  const costMatch = text.match(/(?:cost|price)[\s:]+\$?([\d,.]+)/i);
  if (costMatch) {
    facts.push({
      category: 'financial',
      entity: 'cost',
      key: source || 'unknown',
      value: costMatch[1].trim(),
      tier: 'stable'
    });
  }

  // Pattern: "Model: X" (model assignments)
  const modelMatch = text.match(/model[\s:]+([\w\/\-\.]+)/i);
  if (modelMatch) {
    facts.push({
      category: 'config',
      entity: 'model',
      key: 'assignment',
      value: modelMatch[1].trim(),
      tier: 'permanent'
    });
  }

  // Pattern: GitHub repos
  const repoMatch = text.match(/https:\/\/github\.com\/([^\/]+\/[^\/\s]+)/);
  if (repoMatch) {
    facts.push({
      category: 'repository',
      entity: 'github',
      key: repoMatch[1].trim(),
      value: 'created',
      tier: 'stable'
    });
  }

  return facts;
}

function processFile(filePath) {
  const content = fs.readFileSync(filePath, 'utf8');
  const source = path.basename(filePath);
  const facts = extractFacts(content, source);
  
  let added = 0;
  for (const fact of facts) {
    try {
      mem.addFact(fact.category, fact.entity, fact.key, fact.value, {
        source,
        tier: fact.tier
      });
      added++;
    } catch (e) {
      console.error(`Error adding fact: ${e.message}`);
    }
  }
  
  return added;
}

function scanDirectory(dir, days = 7) {
  const cutoff = new Date();
  cutoff.setDate(cutoff.getDate() - days);
  
  let totalAdded = 0;
  
  function scan(folder) {
    if (!fs.existsSync(folder)) return;
    
    const items = fs.readdirSync(folder, { withFileTypes: true });
    
    for (const item of items) {
      const fullPath = path.join(folder, item.name);
      
      if (item.isDirectory()) {
        // Check if directory name is a date
        const dateMatch = item.name.match(/(\d{4})-(\d{2})-(\d{2})/);
        if (dateMatch) {
          const dirDate = new Date(`${dateMatch[1]}-${dateMatch[2]}-${dateMatch[3]}`);
          if (dirDate >= cutoff) {
            scan(fullPath);
          }
        }
      } else if (item.name.endsWith('.md')) {
        const stat = fs.statSync(fullPath);
        if (stat.mtime >= cutoff) {
          const added = processFile(fullPath);
          if (added > 0) {
            console.log(`  ${item.name}: ${added} facts extracted`);
            totalAdded += added;
          }
        }
      }
    }
  }
  
  scan(dir);
  return totalAdded;
}

// Main
const days = parseInt(process.argv[2], 10) || 7;
const dryRun = process.argv.includes('--dry-run');

console.log(`🔍 Scanning last ${days} days of memory logs...`);
console.log(`📁 Source: ${MEMORY_DIR}`);
if (dryRun) {
  console.log('(Dry run - no data will be saved)');
}
console.log('');

const total = scanDirectory(MEMORY_DIR, days);

console.log('');
console.log(`✅ Extracted ${total} facts from memory logs`);

if (!dryRun && total > 0) {
  const stats = mem.stats();
  console.log(`📊 Total facts in database: ${stats.active}`);
}

mem.close();
