"""Download source video with yt-dlp (Unlicense - public domain, no restrictions)."""
import os
import yt_dlp


def download_video(url: str, out_dir: str) -> str:
    out_template = os.path.join(out_dir, "source.%(ext)s")
    ydl_opts = {
        "outtmpl": out_template,
        "format": "mp4/bestvideo[ext=mp4]+bestaudio[ext=m4a]/best",
        "merge_output_format": "mp4",
        "quiet": True,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    for f in os.listdir(out_dir):
        if f.startswith("source."):
            return os.path.join(out_dir, f)
    raise RuntimeError("Download finished but source file not found")
