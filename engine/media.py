import json
import subprocess


def probe_video(path: str) -> dict:
    """Read duration from the video stream first, not the longer audio/container."""
    command = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,duration,duration_ts,time_base",
        "-of", "json", path,
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe failed")
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    duration = 0.0
    if video_stream:
        try:
            duration = float(video_stream.get("duration") or 0)
        except (TypeError, ValueError):
            duration = 0.0
        if duration <= 0 and video_stream.get("duration_ts") and video_stream.get("time_base"):
            try:
                numerator, denominator = video_stream["time_base"].split("/")
                duration = float(video_stream["duration_ts"]) * float(numerator) / float(denominator)
            except (ValueError, ZeroDivisionError):
                duration = 0.0
    if duration <= 0:
        try:
            duration = float(data.get("format", {}).get("duration", 0))
        except (TypeError, ValueError):
            duration = 0.0
    if duration <= 0:
        raise RuntimeError("Could not determine video duration")
    if not video_stream:
        raise RuntimeError("The uploaded file has no video stream")
    return {"duration": duration, "streams": streams}


def validate_mp4(path: str, max_seconds: int) -> dict:
    info = probe_video(path)
    if info["duration"] > max_seconds:
        raise RuntimeError(
            f"Dubbed video is {info['duration']:.1f}s, above the {max_seconds}s limit"
        )
    return info
