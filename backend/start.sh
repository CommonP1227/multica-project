#!/usr/bin/env bash
# CS2 AI Coach Backend - Startup Script
#
# Usage:
#   ./backend/start.sh              # Default port 5000
#   ./backend/start.sh --port 8080  # Custom port
#   ./backend/start.sh --debug      # Debug mode
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_DIR"

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found" >&2
    exit 1
fi

# Install dependencies if needed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

echo "==================================="
echo "  CS2 AI Coach Backend"
echo "  http://localhost:${1:-5000}"
echo "==================================="
echo ""

# Run the server
python3 backend/api_server.py "$@"
