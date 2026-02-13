#!/bin/bash
# LeanOps Office Startup Script
# ==============================

cd "$(dirname "$0")"

# Load environment variables
if [ -f .env ]; then
  echo "📋 Loading .env..."
  export $(grep -v '^#' .env | xargs)
fi

# Check Ollama
echo "🔍 Checking Ollama..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
  echo "✅ Ollama running"
else
  echo "⚠️  Ollama not running - Bobby and Maria won't work"
  echo "   Start with: ollama serve"
fi

# Check OpenRouter key
if [ -z "$OPENROUTER_API_KEY" ]; then
  echo "⚠️  OPENROUTER_API_KEY not set - Tim won't work"
  echo "   Add to .env file"
else
  echo "✅ OpenRouter key configured"
fi

# Start server
PORT=${1:-8080}
echo ""
echo "🏢 Starting LeanOps Office on http://localhost:$PORT"
echo "   Press Ctrl+C to stop"
echo ""

cd office
python3 -m http.server $PORT
