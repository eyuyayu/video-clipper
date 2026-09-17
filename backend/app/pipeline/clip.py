"""
Cuts + reframes a clip with ffmpeg (LGPL when built without --enable-gpl /
--enable-nonfree - keep the default LGPL build on your host, do NOT compile
with libx264-gpl-only flags if you plan to sell this as a closed product).
"""
import subprocess


def export_clip(source_path: str, start: float, end: float, out_path: str):
    duration = max(end - start, 1)
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", source_path,
        "-t", str(duration),
        # crop-to-fill 9:16 vertical, then scale to a standard shorts size
        "-vf",
        "crop='min(in_w,in_h*9/16)':'min(in_h,in_w*16/9)',scale=1080:1920",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        out_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr[-500:]}")
