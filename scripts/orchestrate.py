#!/usr/bin/env python3
"""
LeanOps Orchestrator - Full Workflow Automation
Runs the complete BIBLE workflow from intake to CEO delivery
"""

import json
import os
import sys
import time
import ssl
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

BASE_DIR = Path.home() / "multi-agent-team"
LEDGER_DIR = BASE_DIR / "ledger"
OBSIDIAN_DIR = Path.home() / "Obsidian" / "TeamVault"
OLLAMA_URL = "http://localhost:11434/api/generate"

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE

# Token caps from BIBLE
TOKEN_CAPS = {
    "bobby": 650,
    "maria": 350,
    "tim": 450,
    "tim_code": 2000,
    "meeting": 250,
    "john": 550,
    "ceo_brief": 300
}

class Colors:
    BOBBY = '\033[94m'   # Blue
    MARIA = '\033[95m'   # Magenta
    TIM = '\033[92m'     # Green
    WAUL = '\033[93m'    # Yellow
    JOHN = '\033[91m'    # Red
    END = '\033[0m'


def log(agent: str, msg: str):
    colors = {
        "bobby": Colors.BOBBY,
        "maria": Colors.MARIA,
        "tim": Colors.TIM,
        "waul": Colors.WAUL,
        "john": Colors.JOHN,
        "system": '\033[90m'
    }
    c = colors.get(agent.lower(), '')
    emoji = {"bobby": "📊", "maria": "📝", "tim": "⚙️", "waul": "👨‍💼", "john": "🫡", "system": "🔧"}.get(agent.lower(), "•")
    print(f"{c}{emoji} [{agent.upper()}] {msg}{Colors.END}")


def call_ollama(model: str, prompt: str, max_tokens: int = 500) -> str:
    """Call local Ollama API"""
    try:
        data = json.dumps({
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"num_predict": max_tokens}
        }).encode()
        req = urllib.request.Request(OLLAMA_URL, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read()).get('response', '')
    except Exception as e:
        log("system", f"Ollama error: {e}")
        return f"[ERROR: {e}]"


def call_openrouter(prompt: str, max_tokens: int = 500) -> str:
    """Call OpenRouter for Tim"""
    env_path = BASE_DIR / '.env'
    api_key = ''
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith('OPENROUTER_API_KEY='):
                api_key = line.split('=', 1)[1].strip()
    
    if not api_key:
        log("system", "No OPENROUTER_API_KEY, falling back to Ollama")
        return call_ollama("llama3.2:latest", prompt, max_tokens)
    
    try:
        data = json.dumps({
            "model": "openai/gpt-4o",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens
        }).encode()
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
        )
        with urllib.request.urlopen(req, timeout=60, context=ssl_context) as resp:
            result = json.loads(resp.read())
            return result.get('choices', [{}])[0].get('message', {}).get('content', '')
    except Exception as e:
        log("system", f"OpenRouter error: {e}")
        return call_ollama("llama3.2:latest", prompt, max_tokens)


def call_waul(prompt: str) -> str:
    """Call Waul via kimi-k2.5:cloud"""
    return call_ollama("kimi-k2.5:cloud", f"You are Waul, Trading Floor Manager at LeanOps. {prompt}", 500)


def bobby_decision_packet_v1(task: str, constraints: str = "") -> str:
    """Step 1: Bobby creates Decision Packet v1"""
    log("bobby", "Creating Decision Packet v1...")
    prompt = f"""You are Bobby, Analyst at LeanOps. Create a Decision Packet v1 for this task.

TASK: {task}
CONSTRAINTS: {constraints or "None specified"}

Follow this EXACT structure (≤650 tokens total):

DECISION PACKET v1
1) Problem (1-2 bullets)
2) Constraints (bullets)
3) Assumptions (bullets)
4) Findings (bullets)
5) Options (2-3, each with pros/cons)
6) Recommendation (bullets)
7) Risks + Mitigations (bullets)
8) Implementation Handoff (YAML spec for Tim):
```yaml
spec:
  feature: ""
  requirements: []
  endpoints: []
  files_to_create: []
```
9) Questions for team

Be concrete and actionable. This goes to Tim for implementation."""
    return call_ollama("llama3.2:latest", prompt, TOKEN_CAPS["bobby"])


def lower_bracket_meeting(packet: str, participants: list = ["bobby", "maria", "tim"]) -> str:
    """Step 2: Lower-Bracket Meeting (Type A)"""
    log("system", f"Lower-Bracket Meeting: {', '.join(participants)}")
    
    responses = []
    for agent in participants:
        if agent == "bobby":
            r = call_ollama("llama3.2:latest", f"You are Bobby. Review this packet and give 5 bullets max on feasibility:\n\n{packet[:1000]}", 100)
        elif agent == "maria":
            r = call_ollama("llama3.2:latest", f"You are Maria. Review this packet and give 5 bullets max on what to document:\n\n{packet[:1000]}", 100)
        elif agent == "tim":
            r = call_openrouter(f"You are Tim. Review this packet and give 5 bullets max on implementation approach:\n\n{packet[:1000]}", 100)
        log(agent, r[:150] + "..." if len(r) > 150 else r)
        responses.append(f"{agent.upper()}: {r}")
    
    # Generate meeting YAML
    meeting_yaml = f"""meeting:
  title: "Lower-Bracket Meeting v1"
  date: "{datetime.now().strftime('%Y-%m-%d %H:%M')}"
  agreements:
    - "Packet structure approved"
  disputes: []
  spec_changes: []
  action_items:
    - owner: "tim"
      task: "implement per spec"
    - owner: "maria"
      task: "document outcomes"
"""
    return meeting_yaml


def bobby_decision_packet_v2(v1: str, meeting_yaml: str) -> str:
    """Step 3: Bobby refines to v2"""
    log("bobby", "Creating Decision Packet v2 (incorporating feedback)...")
    prompt = f"""You are Bobby. Update the Decision Packet to v2 based on meeting feedback.

ORIGINAL PACKET:
{v1[:1500]}

MEETING FEEDBACK:
{meeting_yaml}

Create DECISION PACKET v2 with the same structure but refined. Keep ≤650 tokens."""
    return call_ollama("llama3.2:latest", prompt, TOKEN_CAPS["bobby"])


def maria_obsidian_note(packet_v2: str, task_slug: str) -> str:
    """Step 4: Maria creates Obsidian note"""
    log("maria", "Creating Obsidian note...")
    
    prompt = f"""You are Maria, Bookkeeper. Create a minimal Obsidian note from this Decision Packet.

PACKET:
{packet_v2[:1500]}

Use this template (≤350 tokens):
---
title: "{task_slug}"
date: "{datetime.now().strftime('%Y-%m-%d')}"
status: "in_review"
owners: ["Bobby","Maria","Tim"]
---

## Summary
-

## Decisions
-

## Specs
-

## Action Items
- [ ]

## Risks
-"""
    
    note = call_ollama("llama3.2:latest", prompt, TOKEN_CAPS["maria"])
    
    # Save to Obsidian vault
    OBSIDIAN_DIR.mkdir(parents=True, exist_ok=True)
    (OBSIDIAN_DIR / "01_Projects").mkdir(exist_ok=True)
    note_path = OBSIDIAN_DIR / "01_Projects" / f"{datetime.now().strftime('%Y-%m-%d')}__{task_slug}__in_review.md"
    note_path.write_text(note)
    log("maria", f"Saved: {note_path}")
    return note


def tim_implementation(packet_v2: str, maria_note: str, task_slug: str) -> Dict[str, str]:
    """Step 5: Tim implements"""
    log("tim", "Implementing from spec...")
    
    prompt = f"""You are Tim, Tech Lead. Implement based on these artifacts.

DECISION PACKET v2 (Implementation Handoff):
{packet_v2[-800:]}

MARIA'S NOTE:
{maria_note[:500]}

Output:
1. Implementation plan (5 bullets max)
2. The actual code (JavaScript or Python)
3. How to run/test
4. Validation steps"""
    
    response = call_openrouter(prompt, TOKEN_CAPS["tim_code"])
    
    # Save implementation
    impl_dir = BASE_DIR / "implementations"
    impl_dir.mkdir(exist_ok=True)
    impl_path = impl_dir / f"{task_slug}.js"
    impl_path.write_text(f"// Task: {task_slug}\n// Generated: {datetime.now().isoformat()}\n\n{response}")
    log("tim", f"Code saved: {impl_path}")
    
    return {"response": response, "file": str(impl_path)}


def pre_final_meeting(packet: str, maria_note: str, tim_impl: Dict) -> str:
    """Step 6: Pre-Final Meeting"""
    log("system", "Pre-Final Meeting: bobby, maria, tim")
    
    meeting_yaml = f"""meeting:
  title: "Pre-Final Check"
  date: "{datetime.now().strftime('%Y-%m-%d %H:%M')}"
  ready:
    - "Decision Packet v2 complete"
    - "Maria note saved"
    - "Tim implementation at {tim_impl.get('file', 'N/A')}"
  gaps: []
  polish: []
  action_items: []
"""
    return meeting_yaml


def maria_note_update(original_note: str, tim_impl: Dict, pre_final: str) -> str:
    """Step 7: Maria updates note"""
    log("maria", "Updating note with artifacts...")
    
    update = f"""
## Artifacts
- Implementation: `{tim_impl.get('file', 'N/A')}`
- Pre-Final Meeting: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## Validation
- [ ] Code reviewed
- [ ] Tests pass
"""
    return original_note + "\n" + update


def waul_review(packet: str, maria_note: str, tim_impl: Dict) -> str:
    """Waul reviews before John (saves John's API costs)"""
    log("waul", "Reviewing package before escalating to John...")
    
    prompt = f"""Review this package for quality before it goes to the VP (John).

Decision Packet summary: {packet[:500]}
Maria's note summary: {maria_note[:300]}
Tim's implementation file: {tim_impl.get('file', 'N/A')}

Give:
1. Quality assessment (2 bullets)
2. PASS or NEEDS_WORK
3. If NEEDS_WORK, what's missing

Be brief and direct."""
    
    return call_waul(prompt)


def john_final_review(packet: str, maria_note: str, tim_impl: Dict, pre_final: str, waul_review: str) -> Dict[str, Any]:
    """Step 8: John's Final Review (VP Gate)"""
    log("john", "Final review...")
    
    # In real implementation, this would call Claude via OpenClaw
    # For now, simulate with the approval logic
    
    review_package = f"""
FINAL REVIEW PACKAGE

1. DECISION PACKET v2 (summary):
{packet[:600]}

2. MARIA'S NOTE:
{maria_note[:400]}

3. TIM'S IMPLEMENTATION:
File: {tim_impl.get('file', 'N/A')}

4. PRE-FINAL MEETING:
{pre_final[:200]}

5. WAUL'S REVIEW:
{waul_review}
"""
    
    # Simulate John's decision based on Waul's review
    if "PASS" in waul_review.upper():
        decision = "APPROVED"
        notes = "Package meets standards. Ship it."
    else:
        decision = "NEEDS_WORK"
        notes = "See Waul's feedback for required changes."
    
    log("john", f"Decision: {decision}")
    return {"decision": decision, "notes": notes, "package": review_package}


def ceo_brief(john_decision: Dict, task: str) -> str:
    """Step 9: CEO Delivery"""
    if john_decision["decision"] != "APPROVED":
        return None
    
    log("system", "Generating CEO Brief...")
    
    brief = f"""## CEO Brief: {task}

**Status:** ✅ APPROVED by VP

**Summary:**
{john_decision.get('notes', 'Approved')}

**What's Ready:**
- Implementation complete
- Documentation updated
- Ready to deploy

**Next Steps:**
- Deploy to production
- Monitor metrics
- Review in 1 week

**Decision Needed:** None at this time.
"""
    
    # Save to ledger
    (LEDGER_DIR / "ceo_briefs").mkdir(exist_ok=True)
    brief_path = LEDGER_DIR / "ceo_briefs" / f"{datetime.now().strftime('%Y%m%d_%H%M')}_brief.md"
    brief_path.write_text(brief)
    log("system", f"CEO Brief saved: {brief_path}")
    return brief


def run_full_pipeline(task: str, constraints: str = "") -> Dict[str, Any]:
    """Run the complete BIBLE workflow"""
    print("\n" + "="*60)
    print(f"🏢 LeanOps Pipeline Starting")
    print(f"📋 Task: {task}")
    print("="*60 + "\n")
    
    task_slug = task.lower().replace(" ", "-")[:30]
    results = {"task": task, "task_slug": task_slug, "started_at": datetime.now().isoformat()}
    
    # Step 1: Bobby Decision Packet v1
    packet_v1 = bobby_decision_packet_v1(task, constraints)
    results["packet_v1"] = packet_v1
    
    # Step 2: Lower-Bracket Meeting
    meeting_v1 = lower_bracket_meeting(packet_v1)
    results["meeting_v1"] = meeting_v1
    
    # Step 3: Bobby Decision Packet v2
    packet_v2 = bobby_decision_packet_v2(packet_v1, meeting_v1)
    results["packet_v2"] = packet_v2
    
    # Step 4: Maria Obsidian Note
    maria_note = maria_obsidian_note(packet_v2, task_slug)
    results["maria_note"] = maria_note
    
    # Step 5: Tim Implementation
    tim_impl = tim_implementation(packet_v2, maria_note, task_slug)
    results["tim_impl"] = tim_impl
    
    # Step 6: Pre-Final Meeting
    pre_final = pre_final_meeting(packet_v2, maria_note, tim_impl)
    results["pre_final"] = pre_final
    
    # Step 7: Maria Note Update
    maria_note_updated = maria_note_update(maria_note, tim_impl, pre_final)
    results["maria_note_updated"] = maria_note_updated
    
    # Waul Review (cost saver)
    waul_result = waul_review(packet_v2, maria_note, tim_impl)
    results["waul_review"] = waul_result
    
    # Step 8: John Final Review
    john_result = john_final_review(packet_v2, maria_note, tim_impl, pre_final, waul_result)
    results["john_review"] = john_result
    
    # Step 9: CEO Brief
    if john_result["decision"] == "APPROVED":
        brief = ceo_brief(john_result, task)
        results["ceo_brief"] = brief
    
    results["completed_at"] = datetime.now().isoformat()
    
    # Save full results
    (LEDGER_DIR / "pipelines").mkdir(exist_ok=True)
    results_path = LEDGER_DIR / "pipelines" / f"{datetime.now().strftime('%Y%m%d_%H%M')}_{task_slug}.json"
    results_path.write_text(json.dumps(results, indent=2, default=str))
    
    print("\n" + "="*60)
    print(f"✅ Pipeline Complete")
    print(f"📊 Decision: {john_result['decision']}")
    print(f"📁 Results: {results_path}")
    print("="*60 + "\n")
    
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python orchestrate.py 'Your task description'")
        print("       python orchestrate.py 'Task' 'Constraints'")
        sys.exit(1)
    
    task = sys.argv[1]
    constraints = sys.argv[2] if len(sys.argv) > 2 else ""
    
    run_full_pipeline(task, constraints)
