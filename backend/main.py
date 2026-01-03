import asyncio
import os
import uuid
from typing import Dict, List, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yt_dlp
from urllib.parse import quote, unquote
from fastapi.responses import FileResponse

import logging

# Configure logging to file for debugging frozen app
log_file = os.path.join(os.environ.get("YMP_DOWNLOAD_DIR", "downloads"), "app.log")
logging.basicConfig(
    filename=log_file, 
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s'
)

app = FastAPI(title="YouTube Media Processor")

# CORS for development convenience
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Constants
# Check for environment variables (set by launcher.py in frozen mode)
DOWNLOAD_DIR = os.environ.get("YMP_DOWNLOAD_DIR", "downloads")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# State
class JobStatus:
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"

import json
from datetime import datetime

DATA_FILE = os.environ.get("YMP_DATA_FILE", "jobs.json")

class Job(BaseModel):
    id: str
    url: str
    status: str
    title: Optional[str] = None
    progress: int = 0
    eta: Optional[str] = None # New field for ETA/Status text
    files: Dict[str, str] = {}
    error: Optional[str] = None
    created_at: str = "" # ISO date string

    def dict(self, *args, **kwargs):
        # Override to ensure clean JSON serialization if needed, 
        # but Pydantic's .dict() usually works fine. 
        # We might use .model_dump() in v2, but stick to compatible way.
        return super().dict(*args, **kwargs)

jobs: Dict[str, Job] = {}

def save_jobs():
    try:
        data = {k: v.dict() for k, v in jobs.items()}
        with open(DATA_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Failed to save jobs: {e}")

def load_jobs():
    global jobs
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                # Reconstruct Job objects
                for k, v in data.items():
                    jobs[k] = Job(**v)
        except Exception as e:
            print(f"Failed to load jobs: {e}")

# Load on startup
load_jobs()

class QueueRequest(BaseModel):
    url: str
    quality: str = "best" # Default to best/4k

# Helper to run yt-dlp
def process_video_task(job_id: str, url: str, quality: str = "best"):
    job = jobs.get(job_id)
    if not job:
        print(f"Job {job_id} not found")
        return

    job.status = JobStatus.PROCESSING
    
    def progress_hook(d):
        if d['status'] == 'downloading':
            try:
                # Parse progress
                p = d.get('_percent_str', '0%').replace('%','')
                # Scale download to 0-50%
                job.progress = int(float(p) * 0.5)
                # Get ETA
                job.eta = f"Downloading... ETA: {d.get('_eta_str', 'Unknown')}"
            except:
                pass
        elif d['status'] == 'finished':
            job.progress = 50
            job.eta = "Processing Download..."

    # Determine format based on quality
    if quality == '1080p':
        format_str = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
    elif quality == '720p':
        format_str = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
    else: # best / 4k
        format_str = 'bestvideo+bestaudio/best'

    # Configure yt-dlp
    ydl_opts = {
        'format': format_str,
        'outtmpl': f'{DOWNLOAD_DIR}/%(title)s.%(ext)s',
        'noplaylist': True,
        'writethumbnail': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': ['zh-Hans', 'zh-Hant', 'zh', 'en'],
        'subtitlesformat': 'vtt',
        'keepvideo': True,
        'merge_output_format': 'mp4',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320',
        }],
        'progress_hooks': [progress_hook],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            job.title = info.get('title', 'Unknown Title')
            job.eta = "Finalizing..."
            job.progress = 55
            
            # Identify generated files
            video_filepath = ydl.prepare_filename(info)
            # ... (File finding logic logic remains same, just condensed context for replacement)
            # video_filepath might be "Title.f401.mp4"
            
            # Robust strategy: Search for files that start with the Title (sanitized implicitly by common prefix)
            generated_files = {}
            found_subtitles = []
            
            basename = os.path.basename(video_filepath)
            # Remove extension
            rootname = os.path.splitext(basename)[0]
            
            # Match regex for .fXXX
            import re
            match = re.match(r'^(.*)\.f[0-9]+$', rootname)
            if match:
                base_prefix = match.group(1)
            else:
                base_prefix = rootname


            for filename in os.listdir(DOWNLOAD_DIR):
                if filename.startswith(base_prefix):
                   # URL encode the filename part of the path
                   # Use /content/ as the base URL path
                   safe_filename = quote(filename)
                   filepath = f"/content/{safe_filename}"
                   
                   if filename.endswith(".mp3"):
                        generated_files['audio'] = filepath
                   elif filename.endswith(".vtt"):
                        # Keep tuple structure (filename, url)
                        found_subtitles.append((filename, filepath))
                   elif filename.endswith((".mp4", ".mkv", ".webm")):
                        if ".f" not in filename: 
                            generated_files['video'] = filepath

            job.progress = 60
            job.eta = "Checking Subtitles..."

            # Smart Subtitle Selection: Prioritize Chinese
            if found_subtitles:
                # Sort orders: .zh-Hans > .zh-Hant > .zh > .en > others
                def get_priority(fname):
                    if '.zh-Hans' in fname: return 0
                    if '.zh-Hant' in fname: return 1
                    if '.zh' in fname: return 2
                    if '.en' in fname: return 3
                    return 4
                
                found_subtitles.sort(key=lambda x: get_priority(x[0]))
                generated_files['subtitle'] = found_subtitles[0][1]
            
            # AI Subtitle Generation Fallback
            if 'subtitle' not in generated_files and 'audio' in generated_files:
                job.progress = 65
                
                # Estimate duration
                duration = info.get('duration', 60) # Default to 60s if unknown
                # Crude estimate for Whisper Base model on likely CPU: 0.2x - 0.5x realtime?
                # Let's say it takes 50% of video duration.
                est_time_sec = int(duration * 0.5)
                est_mins = est_time_sec // 60
                est_secs = est_time_sec % 60
                
                job.eta = f"AI Generating Subs (Est. {est_mins}m {est_secs}s)..."
                
                try:
                    import whisper
                    logging.info(f"Loading Whisper model for job {job.id}...")
                    model = whisper.load_model("base") # Use 'base' for speed/accuracy balance
                    
                    encoded_audio_name = os.path.basename(generated_files['audio'].replace("/content/", ""))
                    audio_real_path = os.path.join(DOWNLOAD_DIR, unquote(encoded_audio_name))
                    
                    logging.info(f"Transcribing {audio_real_path}...")
                    
                    result = model.transcribe(audio_real_path)
                    
                    job.progress = 90
                    job.eta = "Formatting Subtitles..."

                    # Convert to VTT format
                    def format_timestamp(seconds):
                        hours = int(seconds // 3600)
                        minutes = int((seconds % 3600) // 60)
                        seconds = seconds % 60
                        return f"{hours:02}:{minutes:02}:{seconds:06.3f}"

                    vtt_content = "WEBVTT\n\n"
                    for segment in result["segments"]:
                        start = format_timestamp(segment["start"])
                        end = format_timestamp(segment["end"])
                        text = segment["text"].strip()
                        vtt_content += f"{start} --> {end}\n{text}\n\n"
                    
                    # Save VTT file
                    ai_sub_filename = os.path.splitext(os.path.basename(audio_real_path))[0] + ".ai.vtt"
                    ai_sub_path = os.path.join(DOWNLOAD_DIR, ai_sub_filename)
                    
                    with open(ai_sub_path, "w", encoding="utf-8") as f:
                        f.write(vtt_content)
                    
                    logging.info(f"AI Subtitles saved to {ai_sub_path}")
                    generated_files['subtitle'] = f"/content/{quote(ai_sub_filename)}"
                    
                except Exception as e:
                    logging.error(f"AI Subtitle Generation Failed: {e}")
                    job.error = f"Subtitle Gen Failed: {str(e)}" # Show in UI
                    # Don't fail the whole job, just log it
            
            job.files = generated_files
            job.status = JobStatus.COMPLETED
            job.progress = 100
            job.eta = "Done"
            save_jobs() # Save on completion

    except Exception as e:
        job.status = JobStatus.ERROR
        job.error = str(e)
        print(f"Error processing {url}: {e}")
        save_jobs() # Save on error

@app.post("/api/queue", response_model=Job)
async def queue_video(request: QueueRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    new_job = Job(
        id=job_id, 
        url=request.url, 
        status=JobStatus.QUEUED,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    jobs[job_id] = new_job
    save_jobs() # Save on creation
    
    background_tasks.add_task(process_video_task, job_id, request.url, request.quality)
    return new_job

from urllib.parse import quote, unquote

# ...

@app.delete("/api/jobs/{job_id}")
async def delete_job(job_id: str, delete_files: bool = False):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    if delete_files:
        print(f"Deleting files for job {job_id}...")
        
        # 1. Identify valid file stem from existing files
        # Try to find a valid path to derive stem from
        known_paths = []
        if job.files.get('audio'): known_paths.append(job.files['audio'])
        elif job.files.get('video'): known_paths.append(job.files['video'])
        
        file_stem = None
        
        if known_paths:
            # Extract stem from the first available file
            # Path: /content/Title.mp3 -> Title
            try:
                p = known_paths[0]
                if p.startswith("/content/"):
                    encoded_name = p.replace("/content/", "")
                    filename = unquote(encoded_name)
                    # Remove the LAST extension (e.g. .mp3)
                    # We assume the stem is everything before the last dot
                    # But wait, what if title has dots? "Mr. Robot 1.mp3" -> "Mr. Robot 1"
                    # "Video.f123.mp4" -> "Video.f123" (Not good, we want "Video")
                    # Ideally we used the same logic as creation:
                    # But we can just rely on the fact that the audio file usually has the clean stem + .mp3
                    
                    file_stem = os.path.splitext(filename)[0]
                    print(f"Derived deletion stem: {file_stem}")
            except Exception as e:
                print(f"Error deriving stem: {e}")

        # 2. Iterate and delete
        try:
            count = 0
            if file_stem:
                for f in os.listdir(DOWNLOAD_DIR):
                    # SAFETY CHECK:
                    # distinct filenames: "Video 1.mp4", "Video 10.mp4"
                    # stem: "Video 1"
                    # f starts with stem? Yes.
                    # Check what comes after stem. Must be empty or start with '.'
                    if f.startswith(file_stem):
                        suffix = f[len(file_stem):]
                        if suffix == "" or suffix.startswith("."):
                            full_path = os.path.join(DOWNLOAD_DIR, f)
                            try:
                                os.remove(full_path)
                                print(f"Deleted: {f}")
                                count += 1
                            except Exception as e:
                                print(f"Failed to delete {f}: {e}")
            else:
                # Fallback to old method if no stem found
                print("No stem found, falling back to specific keys")
                for key, path in job.files.items():
                    # ... (Simplified fallback: duplicate logic or just rely on main loop usually working)
                    # Let's just do the specific keys if stem failed
                     if path.startswith("/content/"):
                        fname = unquote(path.replace("/content/", ""))
                        fp = os.path.join(DOWNLOAD_DIR, fname)
                        if os.path.exists(fp): os.remove(fp)

            print(f"Total files deleted: {count}")
            
        except Exception as e:
            print(f"Error during bulk deletion: {e}")
                
    del jobs[job_id]
    save_jobs()
    return {"status": "success", "message": "Job deleted"}

@app.get("/api/status", response_model=List[Job])
async def get_status():
    # Return jobs sorted by checking reverse order (newest first)
    return list(reversed(list(jobs.values())))

@app.get("/")
async def read_index():
    return FileResponse("frontend/index.html")

# Mount downloads directory
app.mount("/content", StaticFiles(directory=DOWNLOAD_DIR), name="content")
