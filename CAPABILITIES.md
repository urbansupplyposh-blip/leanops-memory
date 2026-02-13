# 🏠 John's Home - Full System Capabilities

## Computer Access
- **OS:** macOS (Darwin arm64)
- **User:** jarvis
- **Shell:** zsh
- **Home:** /Users/jarvis

## Browser Control ✅
- **Chrome:** Full control via OpenClaw
- **Profile:** openclaw (isolated)
- **Capabilities:**
  - Open/navigate pages
  - Click, type, interact
  - Take screenshots
  - Fill forms
  - Manage tabs

## Available Tools

### Development
| Tool | Version | Purpose |
|------|---------|---------|
| Node.js | v25.6.1 | JavaScript runtime |
| NPM | 11.9.0 | Package manager |
| Python | 3.14.3 | Scripting |
| Git | 2.50.1 | Version control |
| Playwright | ✅ | Browser automation |

### AI Models
| Agent | Provider | Model |
|-------|----------|-------|
| Bobby | Ollama | llama3.2 (FREE) |
| Maria | Ollama | llama3.2 (FREE) |
| Tim | OpenRouter | Codex 5.2 |
| John | OpenClaw | Claude 4.6 |

### OpenClaw Skills
- **gog** - Google Workspace (Gmail, Calendar, Drive, Sheets, Docs)
- **github** - GitHub CLI for repos, issues, PRs
- **obsidian** - Knowledge management
- **summarize** - URL/video transcription
- **peekaboo** - macOS UI automation
- **imsg** - iMessage access
- **weather** - Weather forecasts
- **1password** - Secrets management

## Directory Structure
```
~/multi-agent-team/
├── office/           # Virtual office UI
├── ledger/           # Maria's central memory
│   ├── context/      # Current state
│   ├── projects/     # Project docs
│   ├── meetings/     # Meeting logs
│   └── tasks/        # Task tracking
├── stores/           # E-commerce
│   ├── shopify/
│   ├── stripe/
│   └── inventory/
├── marketing/        # Marketing ops
│   ├── social/
│   ├── email/
│   └── content/
├── scripts/          # Automation scripts
├── tools/            # Custom tools
└── credentials/      # (gitignored) API keys
```

## E-Commerce Readiness

### Can Do Now:
- ✅ Browse and interact with any website
- ✅ Fill forms and create accounts
- ✅ Manage Google services (email, docs, sheets)
- ✅ Version control with GitHub
- ✅ Automated monitoring
- ✅ Content creation and analysis

### For Store Setup:
- Shopify admin access (you provide login)
- Stripe dashboard (you provide login)
- Social media accounts (you provide logins)
- Domain registrar access

## Security Notes
- API keys stored in `~/.env` or `credentials/` (gitignored)
- Browser profile isolated from personal browsing
- All sensitive data stays local

## Quick Commands

```bash
# Start virtual office
cd ~/multi-agent-team && ./start.sh

# Monitor site
~/multi-agent-team/scripts/tim-monitor.sh

# Check team status
curl http://localhost:8086/api/tasks
```

---
*John is operational and ready for business tasks.*
