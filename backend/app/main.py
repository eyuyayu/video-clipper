"""
Video Clipper - Free self-hosted alternative to Opus Clip.
FastAPI backend: async job queue -> yt-dlp download -> faster-whisper transcribe
-> heuristic/LLM highlight scoring -> ffmpeg vertical clip export.

License note: this project glues together MIT/Unlicense/LGPL components only
(yt-dlp = Unlicense, faster-whisper/Whisper weights = MIT, ffmpeg = LGPL when
built without --enable-gpl/--enable-nonfree). Safe for commercial use as long
as you keep ffmpeg on a non-GPL build. See README.md for details.
"""
import os
import uuid
import shutil
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .pipeline.download import download_video
from .pipeline.transcribe import transcribe_audio
from .pipeline.highlight import find_highlights
from .pipeline.clip import export_clip

app = FastAPI(title="Video Clipper API")

# Allow your Vercel frontend to call this API. Set FRONTEND_ORIGIN env var
# on the backend host to your real Vercel URL once deployed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.environ.get("FRONTEND_ORIGIN", "*")],
    allow_methods=["*"],
    allow_headers=["*"],
)

STORAGE_DIR = os.environ.get("STORAGE_DIR", "storage")
os.makedirs(STORAGE_DIR, exist_ok=True)
app.mount("/files", StaticFiles(directory=STORAGE_DIR), name="files")

# In-memory job store. Fine for a single small instance / MVP.
# Swap for Redis if you scale beyond one worker.
JOBS: dict[str, dict] = {}


class ClipRequest(BaseModel):
    url: str
    max_clips: int = 3


def run_pipeline(job_id: str, url: str, max_clips: int):
    job_dir = os.path.join(STORAGE_DIR, job_id)
    os.makedirs(job_dir, exist_ok=True)
    try:
        JOBS[job_id]["status"] = "downloading"
        video_path = download_video(url, job_dir)

        JOBS[job_id]["status"] = "transcribing"
        segments = transcribe_audio(video_path, job_dir)

        JOBS[job_id]["status"] = "finding_highlights"
        highlights = find_highlights(segments, max_clips=max_clips)

        JOBS[job_id]["status"] = "exporting_clips"
        clip_paths = []
        for i, h in enumerate(highlights):
            out_path = os.path.join(job_dir, f"clip_{i}.mp4")
            export_clip(video_path, h["start"], h["end"], out_path)
            clip_paths.append(f"/files/{job_id}/clip_{i}.mp4")

        JOBS[job_id]["status"] = "done"
        JOBS[job_id]["clips"] = clip_paths
        JOBS[job_id]["highlights"] = highlights
    except Exception as e:
        JOBS[job_id]["status"] = "error"
        JOBS[job_id]["error"] = str(e)


@app.post("/jobs")
def create_job(req: ClipRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"status": "queued", "clips": [], "error": None}
    background_tasks.add_task(run_pipeline, job_id, req.url, req.max_clips)
    return {"job_id": job_id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@app.get("/health")
def health():
    return {"status": "ok"}
