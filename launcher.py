import sys
import os
import threading
import webbrowser
import time
import multiprocessing
import uvicorn
# from backend.main import app  <-- Moved inside main()

def open_browser():
    """Waits a moment for the server to start, then opens the browser."""
    time.sleep(2)
    webbrowser.open("http://127.0.0.1:8000")

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

def main():
    # Essential for PyInstaller on Windows to avoid spawning infinite processes
    multiprocessing.freeze_support()

    print("🚀 Starting YouTube Media Processor...")
    
    # 1. Update paths for static files if frozen
    # In main.py, we mount "frontend". We need to make sure 'frontend' directory exists 
    # relative to the working directory or adjust main.py to use resource_path.
    # A cleaner way for FastAPI + PyInstaller is to chdir to the extraction location 
    # OR ensure backend.main uses an environment variable for the frontend path.
    
    # Strategy: We will tell main.py where to look via env var if needed, 
    # but Uvicorn/FastAPI serves from CWD usually.
    # When frozen, sys.executable is the binary.
    # We should set the CWD to where the binary is (or _MEIPASS) so relative paths work?
    # Actually, PyInstaller usually sets CWD to the executable's folder, BUT _MEIPASS is where content is.
    
    # Let's check where we are running.
    if getattr(sys, 'frozen', False):
        # If frozen, we are likely in a temporary directory or the app bundle.
        # We need to make sure 'downloads' persists OUTSIDE the temp bundle.
        # macOS App Bundle: .app/Contents/MacOS/
        # Windows: .exe folder
        
        # User Configuration/Downloads Directory
        # Use simple strategy: Next to the executable (or ~/Downloads/YMP_Downloads)
        
        # Determine executable path
        bundle_dir = os.path.dirname(sys.executable)
        
        # Use Users Downloads folder for actual downloads to be safe/accessible
        user_downloads = os.path.join(os.path.expanduser("~"), "Downloads", "YouTube-Processor-Downloads")
        if not os.path.exists(user_downloads):
            os.makedirs(user_downloads)
            
        print(f"📂 Download Directory: {user_downloads}")
        
        # IMPORTANT: We need to patch the DOWNLOAD_DIR in backend.main dynamically
        # or set an env var that main.py reads.
        os.environ["YMP_DOWNLOAD_DIR"] = user_downloads
        
        # Also need to find 'frontend' in _MEIPASS
        # backend.main does: app.mount("/", StaticFiles(directory="frontend")...)
        # This looks for "frontend" in CWD.
        # We should change CWD to _MEIPASS so it finds "frontend" easily?
        # BUT if we change CWD, where does it write other stuff?
        # It writes to DOWNLOAD_DIR (which we just fixed presumably) and maybe "jobs.json".
        
        # jobs.json should also persist!
        os.environ["YMP_DATA_FILE"] = os.path.join(user_downloads, "history.json")
        
        # Now, change CWD to internal MEIPASS so FastAPI finds 'frontend' relative to it
        os.chdir(sys._MEIPASS)
        
    else:
        # Dev mode: use local directory
        pass

    # 2. Check for FFmpeg
    # If not found in path, warn user.
    # (Future optimization: Bundle ffmpeg)
    
    # 3. Start Browser Thread
    threading.Thread(target=open_browser, daemon=True).start()

    # 4. Port Cleanup (Mac/Linux only)
    # Check if port 8000 is occupied and kill it to prevent startup failure
    if not sys.platform.startswith("win"):
        try:
            import subprocess
            # Find PID on port 8000
            cmd = "lsof -t -i:8000"
            pid = subprocess.check_output(cmd, shell=True).decode().strip()
            if pid:
                print(f"⚠️  Port 8000 is use by PID {pid}. Killing it...")
                subprocess.run(f"kill -9 {pid}", shell=True)
                time.sleep(1) # Wait for release
        except Exception:
            pass # Ignore errors (e.g. no process found)

    # 5. Start Server
    # Note: 'reload' must be False for frozen apps
    # IMPORT HERE to ensure env vars are set before backend.main initializes
    from backend.main import app
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

if __name__ == "__main__":
    main()
