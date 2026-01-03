#!/bin/bash

# ==============================================================================
# Youtube Processor - One-Click Launcher for macOS
# ==============================================================================

# 1. Navigate to the script's directory (Crucial for double-clicking)
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "============================================"
echo "   🚀 Starting YouTube Media Processor..."
echo "============================================"
echo ""

# 2. Check for FFmpeg (Required dependency)
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ Error: FFmpeg is not installed."
    echo "👉 Please install it easily using Homebrew: 'brew install ffmpeg'"
    echo "   Or download from https://ffmpeg.org/download.html"
    echo ""
    read -p "Press [Enter] to exit..."
    exit 1
fi

# 3. Check/Setup Python Environment
if [ ! -d ".venv" ]; then
    echo "📦 First time setup: Creating Python environment..."
    echo "   (This may take a few minutes if downloading AI models)"
    chmod +x setup.sh
    ./setup.sh
else
    echo "✅ Environment found."
fi

# 4. Activate Environment
source .venv/bin/activate

# 5. Launch Application
# Open browser in background after 2 seconds
(sleep 2 && open "http://localhost:8000") &

echo "✅ Server starting..."
echo "🌐 Opening web interface at http://localhost:8000"
echo "------------------------------------------------"
echo "⚠️  Do not close this window while using the app."
echo "------------------------------------------------"

# Clear existing process on port 8000
if lsof -t -i:8000 > /dev/null; then
    echo "♻️  Found existing process on port 8000. Configuring clean slate..."
    kill -9 $(lsof -t -i:8000)
fi

# Start uvicorn without reload for stability in production use
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000 --log-level info
