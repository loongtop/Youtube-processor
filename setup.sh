#!/bin/bash

# Tester Agent: Environment Setup
echo ">> Checking Dependencies..."

# Check ffmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "ffmpeg could not be found. Please install it (e.g., brew install ffmpeg)"
    # Attempt to install via brew if available
    if command -v brew &> /dev/null; then
        echo "Attempting to install ffmpeg via Homebrew..."
        brew install ffmpeg
    else
        echo "Error: Homebrew not found. Cannot auto-install ffmpeg."
        exit 1
    fi
else
    echo "ffmpeg found."
fi

# Setup Python Venv
if [ ! -d ".venv" ]; then
    echo ">> Creating Virtual Environment (.venv)..."
    python3 -m venv .venv
fi

echo ">> Activating Virtual Environment..."
source .venv/bin/activate

echo ">> Installing Requirements..."
pip install -r requirements.txt

echo ">> Starting Application..."
echo "Access the UI at http://localhost:8000"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
