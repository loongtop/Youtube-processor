# API Specification

## Base URL
`http://localhost:8000`

## Endpoints

### 1. Submit Download Job
**URL**: `/api/queue`
**Method**: `POST`
**Content-Type**: `application/json`

**Request Body**:
```json
{
  "url": "https://www.youtube.com/watch?v=..."
}
```

**Response (200 OK)**:
```json
{
  "id": "550e8400-e29b-...",
  "status": "queued",
  "message": "Job queued successfully"
}
```

---

### 2. Check Job Status
**URL**: `/api/status`
**Method**: `GET`
**Query Params**: None (Returns all jobs) or `?id=...` (Optional implementation)
*Refinement: For this MVP, we will return a list of recent jobs.*

**Response (200 OK)**:
```json
[
  {
    "id": "550e8400-e29b-...",
    "url": "https://youtu.be/...",
    "status": "processing", // queued, processing, completed, error
    "title": "Video Title",
    "progress": 45, // percentage
    "files": {},
    "error": null
  },
  {
    "id": "661f...",
    "status": "completed",
    "files": {
        "video": "/content/video_123.mp4",
        "audio": "/content/audio_123.mp3",
        "subtitle": "/content/sub_123.vtt"
    }
  }
]
```

---

### 3. Download Content
**URL**: `/content/{filename}`
**Method**: `GET`
**Description**: Serves static files from the `downloads/` directory.

### 4. Delete Job
**URL**: `/api/jobs/{job_id}`
**Method**: `DELETE`
**Query Params**: 
- `delete_files` (boolean, default=false): If true, deletes the associated downloaded files from disk.

**Response (200 OK)**:
```json
{
  "status": "success",
  "message": "Job deleted"
}
```

## Design Details
- **Frontend**: `frontend/index.html` serves as the UI.
- **Backend structure**:
    - `app.py`: Main entry point.
    - `StaticFiles`: Mounts `frontend/` to `/`.
    - `CORS`: Enabled for local dev (though not strictly needed if serving from same origin).
