import os
import re

DOWNLOAD_DIR = "downloads"

# Mock the logic in backend/main.py
def check_matching():
    print("Listing downloads dictionary:")
    files = os.listdir(DOWNLOAD_DIR)
    for f in files:
        print(f" - {f}")

    print("\n--- Simulating Logic ---\n")

    # Pick a sample video file from the list to simulate 'prepare_filename' return
    # We saw "ALL in AI： 為什麼你要立即開始Vibe Coding？.f401.mp4" in previous ls
    # Let's try to find it dynamically
    
    sample_video = None
    for f in files:
        if '.f401.mp4' in f:
            sample_video = f
            break
            
    if not sample_video:
        # Try another one if that one isn't there
        for f in files:
             if f.endswith('.mp4') and '.f' in f:
                 sample_video = f
                 break
    
    if not sample_video:
        print("No sample .fXXX.mp4 video found to test logic.")
        return

    print(f"Simulated prepare_filename result: {sample_video}")
    
    # Logic copy-pasted (roughly) from main.py
    basename = os.path.basename(sample_video)
    rootname = os.path.splitext(basename)[0]
    
    print(f"Rootname: {rootname}")
    
    match = re.match(r'^(.*)\.f[0-9]+$', rootname)
    if match:
        base_prefix = match.group(1)
        print(f"Regex Matched! Base Prefix: '{base_prefix}'")
    else:
        base_prefix = rootname
        print(f"Regex Failed. Base Prefix: '{base_prefix}'")

    print(f"Looking for files starting with: '{base_prefix}'")
    
    found_subtitles = []
    generated_files = {}
    
    for filename in os.listdir(DOWNLOAD_DIR):
        if filename.startswith(base_prefix):
           if filename.endswith(".mp3"):
                generated_files['audio'] = filename
           elif filename.endswith(".vtt"):
                found_subtitles.append(filename)
           elif filename.endswith((".mp4", ".mkv", ".webm")):
                if ".f" not in filename: 
                    generated_files['video'] = filename
    
    print("\nResults:")
    print(f"Found Audio: {generated_files.get('audio')}")
    print(f"Found Video: {generated_files.get('video')}")
    print(f"Found Subtitles (Raw): {found_subtitles}")
    
    if found_subtitles:
        def get_priority(fname):
            if '.zh-Hans' in fname: return 0
            if '.zh-Hant' in fname: return 1
            if '.zh' in fname: return 2
            if '.en' in fname: return 3
            return 4
        
        found_subtitles.sort(key=lambda x: get_priority(x))
        print(f"Selected Subtitle: {found_subtitles[0]}")
    else:
        print("NO SUBTITLES FOUND matches.")

if __name__ == "__main__":
    if os.path.exists(DOWNLOAD_DIR):
        check_matching()
    else:
        print(f"{DOWNLOAD_DIR} does not exist.")
