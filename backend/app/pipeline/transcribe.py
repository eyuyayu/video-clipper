"""
Transcription step.

Two modes, both free:
1. LOCAL (default): faster-whisper "tiny" model, MIT licensed, runs on CPU.
   Needs ~1GB RAM free - workable on Render's free 512MB ONLY if you also
   free up ffmpeg's memory footprint; on very tight free tiers, use mode 2.
2. GROQ (recommended for free-tier hosts with 512MB RAM): calls Groq's
   hosted Whisper-large-v3 API. Groq's free tier is generous and the model
   never touches your server's RAM. Set GROQ_API_KEY env var to enable.
"""
import os
import httpx

USE_GROQ = bool(os.environ.get("GROQ_API_KEY"))

if not USE_GROQ:
    from faster_whisper import WhisperModel
    _model = None

    def _get_model():
        global _model
        if _model is None:
            # "tiny" keeps RAM usage low; bump to "base"/"small" if your
            # host has more memory.
            _model = WhisperModel("tiny", device="cpu", compute_type="int8")
        return _model


def transcribe_audio(video_path: str, job_dir: str) -> list[dict]:
    if USE_GROQ:
        return _transcribe_groq(video_path)
    return _transcribe_local(video_path)


def _transcribe_local(video_path: str) -> list[dict]:
    model = _get_model()
    segments, _info = model.transcribe(video_path, word_timestamps=False)
    return [
        {"start": s.start, "end": s.end, "text": s.text.strip()}
        for s in segments
    ]


def _transcribe_groq(video_path: str) -> list[dict]:
    api_key = os.environ["GROQ_API_KEY"]
    with open(video_path, "rb") as f:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": f},
            data={"model": "whisper-large-v3", "response_format": "verbose_json"},
            timeout=300,
        )
    resp.raise_for_status()
    data = resp.json()
    return [
        {"start": seg["start"], "end": seg["end"], "text": seg["text"].strip()}
        for seg in data.get("segments", [])
    ]
