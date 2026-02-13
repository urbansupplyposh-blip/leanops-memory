# 🧪 Sandbox Policy

## Environment Separation

| Environment | Port Range | Purpose |
|-------------|------------|---------|
| **Trading Floor** | 8080-8089 | Core office UI, team dashboard |
| **API Server** | 8085-8086 | Backend for trading floor |
| **Sandbox** | 9000-9099 | New ventures, experiments |

## Rules

### Trading Floor (PROTECTED)
- ❌ Do NOT modify without explicit approval
- ❌ Do NOT run new code here
- ✅ Tim monitors and maintains
- ✅ Bug fixes only

### Sandbox (EXPERIMENTAL)
- ✅ All new ventures build here
- ✅ Free to experiment
- ✅ Failures don't affect trading floor
- ✅ Each venture gets own folder

## Directory Structure
```
~/multi-agent-team/
├── office/              # Trading floor (PROTECTED)
├── server.py            # API (PROTECTED)
├── sandbox/             # Experiments (SAFE)
│   └── ventures/
│       ├── invoice-generator/
│       └── [future ventures]/
└── ledger/              # Documentation
```

## Starting Servers

```bash
# Trading floor (Tim manages)
cd ~/multi-agent-team/office && python3 -m http.server 8080

# Sandbox ventures
cd ~/multi-agent-team/sandbox/ventures && python3 -m http.server 9000
```

## Waul's Standing Orders
1. ALL new ventures go in `sandbox/ventures/`
2. NEVER touch `office/` without approval
3. Test in sandbox BEFORE proposing production changes
