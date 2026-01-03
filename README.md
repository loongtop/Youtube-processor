# YouTube Media Processor

A persistent Web Application for downloading and processing YouTube media (4K Video, 320kbps MP3, Subtitles) with a modern UI.

## Features
- **High Quality Video**: Downloads up to 4K resolution.
- **Audio Extraction**: Converts to MP3 320kbps with metadata.
- **Smart Subtitles**: 
    - Auto-fetches official VTT/SRT subtitles (Prioritizes Chinese/English).
    - **AI Generation**: Uses OpenAI Whisper (local model) to generate subtitles if none exist.
- **Embedded Player**: Play video/audio directly in the browser.
- **Queue System**: Process multiple links in the background.
- **File Management**: Manage and delete downloaded files via the UI.

## Quick Start (macOS)

### One-Click Launcher
Double-click the **`RunApp.command`** file in the project directory.

> **Note**: The first run may take a few minutes to download the Whisper AI model and set up the environment.

### Terminal Setup
If you prefer the terminal:

```bash
cd /Users/leocui/Downloads/Youtube-processor
chmod +x setup.sh
./setup.sh
```

This script will:
1.  Check/Install `ffmpeg` (via Homebrew if strictly needed, or verify existence).
2.  Create a virtual environment (`.venv`).
3.  Install dependencies (`fastapi`, `yt-dlp`, `openai-whisper`, etc.).
4.  Start the server.

## Usage
Once the server is running, open your browser to:
**http://localhost:8000**

1. Paste a YouTube URL.
2. Click "Download" (or "Queue").
3. Wait for processing (Progress and ETA are shown).
4. Play or Download the files directly from the dashboard.

## Project Structure
- `backend/`: FastAPI application and logic.
- `frontend/`: Static HTML/JS interface.
- `downloads/`: storage for media files (ignored by git).
- `setup.sh`: Installation script.
- `RunApp.command`: macOS clickable launcher (script based).
- `launcher.py`: Entry point for compiled app.
- `build_mac.spec`: PyInstaller configuration.

## Standalone Application (No Python Required)
You can build a self-contained application that requires no manual installation of Python or dependencies.

### macOS App
Build the `.app` bundle:
```bash
pyinstaller --clean build_mac.spec
```
The app will be generated in `dist/YoutubeMediaProcessor.app`.

### Windows Exe
See **[BUILD_WINDOWS.md](BUILD_WINDOWS.md)** for instructions on generating a `.exe` file.

## Manual Run (Dev)
```bash
# 1. Create/Activate venv
python3 -m venv .venv
source .venv/bin/activate

# 2. Install deps
pip install -r requirements.txt

# 3. Run Server
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
