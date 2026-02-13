#!/bin/bash
# LeanOps Pixel Office Server

PORT=${1:-8080}
DIR="$(dirname "$0")"

echo "🎮 Starting LeanOps Pixel Office on http://localhost:$PORT"
echo "   Press Ctrl+C to stop"

cd "$DIR"

# Serve the pixel office version
if command -v python3 &> /dev/null; then
  # Rename to serve pixel version as default
  if [ -f "index-pixel.html" ]; then
    cp index.html index-original.html 2>/dev/null
    cp index-pixel.html index.html
  fi
  python3 -m http.server $PORT
elif command -v npx &> /dev/null; then
  npx serve -p $PORT
else
  echo "Error: Need python3 or npx to serve"
  exit 1
fi
