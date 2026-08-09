#!/usr/bin/env bash
set -e

AIRLLM_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$AIRLLM_DIR"

echo "=== Launching Local 70B+ AI Agent Desktop App ==="

# Activate Virtual Environment
if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
fi

# Check if Backend is already running on port 7860
if ! curl -s http://127.0.0.1:7860/api/status > /dev/null; then
    echo "[*] Starting local agent backend server on http://127.0.0.1:7860..."
    python3 local_agent_backend.py > local_agent_backend.log 2>&1 &
    
    # Wait for server to bind port 7860
    for i in {1..10}; do
        if curl -s http://127.0.0.1:7860/api/status > /dev/null; then
            echo "[✓] Backend server is up and listening."
            break
        fi
        sleep 0.5
    done
else
    echo "[✓] Backend server is already running."
fi

# Open Desktop Window Mode in Google Chrome (or default browser)
if command -v google-chrome > /dev/null; then
    echo "[*] Launching Desktop Window via Google Chrome..."
    google-chrome --app="http://127.0.0.1:7860" --user-data-dir="/tmp/chrome_local_agent_profile" > /dev/null 2>&1 &
elif command -v chromium > /dev/null; then
    echo "[*] Launching Desktop Window via Chromium..."
    chromium --app="http://127.0.0.1:7860" > /dev/null 2>&1 &
else
    echo "[*] Opening in system default web browser..."
    xdg-open "http://127.0.0.1:7860" > /dev/null 2>&1 &
fi

echo "=== Desktop Agent Launched Successfully! ==="
