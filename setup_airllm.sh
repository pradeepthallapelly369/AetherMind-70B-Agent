#!/usr/bin/env bash
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "=== Initializing AirLLM Environment ==="

if [ ! -d ".venv" ]; then
    echo "[1/3] Creating Python virtual environment in .venv..."
    python3 -m venv .venv
else
    echo "[1/3] Virtual environment .venv already exists."
fi

echo "[2/3] Activating virtual environment and upgrading pip..."
source .venv/bin/activate
pip install --upgrade pip setuptools wheel

echo "[3/3] Installing AirLLM and required dependencies..."
# Install PyTorch and core transformers stack
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install airllm tqdm sentencepiece einops


echo "=== Setup Complete! ==="
echo "To activate the environment manually: source AirLLM/.venv/bin/activate"
