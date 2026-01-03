#!/bin/bash

# Get directory of this script to ensure we run from project root
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# 1. Check if setup is needed
if [ ! -d ".venv" ]; then
    echo ">> Environment not found. Running setup..."
    chmod +x setup.sh
    ./setup.sh
    exit 0
fi

# 2. Activate Environment
echo ">> Activating Python Environment..."
source .venv/bin/activate

# 3. Open Frontend in Browser (in background so we don't block)
echo ">> Opening Web UI..."
sleep 2 && open "http://localhost:8000" &

# 4. Kill existing process on port 8000
if lsof -t -i:8000 > /dev/null; then
    echo ">> Port 8000 is locally in use. Putting it down..."
    kill -9 $(lsof -t -i:8000)
fi

# 5. Start Backend (which serves Frontend)
echo ">> Starting Server..."
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000
