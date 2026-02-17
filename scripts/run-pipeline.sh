#!/bin/bash
# LeanOps One-Click Pipeline
# Usage: ./run-pipeline.sh "Your task description"

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"

if [ -z "$1" ]; then
    echo "🏢 LeanOps Pipeline"
    echo ""
    echo "Usage: ./run-pipeline.sh 'Your task description' ['Constraints']"
    echo ""
    echo "Examples:"
    echo "  ./run-pipeline.sh 'Build a landing page for QuickPoll'"
    echo "  ./run-pipeline.sh 'Add user authentication' 'Must use OAuth, no passwords'"
    exit 1
fi

TASK="$1"
CONSTRAINTS="${2:-}"

# Ensure Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "⚠️  Ollama not running. Starting..."
    ollama serve &
    sleep 3
fi

# Run the orchestrator
cd "$BASE_DIR"
python3 scripts/orchestrate.py "$TASK" "$CONSTRAINTS"
