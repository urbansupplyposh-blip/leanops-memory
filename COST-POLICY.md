# 💰 LeanOps Cost Policy

## Model Costs (Per Agent)

| Agent | Provider | Model | Cost |
|-------|----------|-------|------|
| 📊 Bobby | Ollama | llama3.2 | **FREE** (local) |
| 📝 Maria | Ollama | llama3.2 | **FREE** (local) |
| ⚙️ Tim | OpenRouter | Codex 5.2 | ~$0.003/1K tokens |
| 🫡 John | OpenClaw | Claude 4.6 | ~$0.015/1K tokens |

## Task Delegation Rules

### Bobby (FREE - Use liberally)
- ✅ Analysis and research
- ✅ Implementation specs
- ✅ Meeting summaries
- ✅ Low-effort reasoning
- ✅ Data processing
- ✅ First-pass reviews

### Maria (FREE - Use liberally)
- ✅ Documentation
- ✅ Ledger updates
- ✅ Meeting notes
- ✅ Project tracking

### Tim (MODERATE - All coding)
- ✅ ALL code writing
- ✅ Technical implementation
- ✅ Bug fixes
- ✅ Site monitoring
- ✅ Architecture decisions
- ❌ No analysis tasks (give to Bobby)

### John (EXPENSIVE - Final gate ONLY)
- ✅ Final approval/rejection
- ✅ Quality reviews (after team completes)
- ✅ Critical escalations
- ❌ NO brainstorming
- ❌ NO first-pass work
- ❌ NO coding tasks
- ❌ NO analysis tasks

## Workflow Order

```
1. Bobby analyzes (FREE)
2. Maria documents (FREE)
3. Tim implements (MODERATE)
4. John reviews ONLY if needed (EXPENSIVE)
```

## Cost Optimization Rules

1. **Default to Bobby** for any thinking/analysis
2. **Only Tim writes code** - no one else
3. **John sees finished work only** - never drafts
4. **Maria tracks everything** - creates audit trail

## Emergency Override

If a task REQUIRES John's reasoning mid-workflow:
- Document why in the Ledger
- Keep John's input under 200 tokens
- Return to cheaper models immediately
