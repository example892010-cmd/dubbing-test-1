import json
import subprocess


def probe_video(path: str) -> dict:
    """
    Read the actual video-stream duration rather than the container's overall
    duration. Some files have audio that extends slightly beyond the video,
    which can make format.duration report (for example) 60.3s for a 59s video.
    """
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration:stream=codec_type,duration,duration_ts,time_base,width,height",
        "-of", "json",
        path,
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffprobe failed")

    data = json.loads(result.stdout)
    streams = data.get("streams", [])

    # Prefer the video stream duration. The container duration can be longer
    # when an audio stream has trailing padding or extra samples.
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    duration = None

    for stream in video_streams:
        stream_duration = stream.get("duration")
        if stream_duration not in (None, "N/A"):
            try:
                duration = float(stream_duration)
                break
            except (TypeError, ValueError):
                pass

        # Fallback for streams exposing duration_ts + time_base only.
        duration_ts = stream.get("duration_ts")
        time_base = stream.get("time_base")
        if duration_ts not in (None, "N/A") and time_base:
            try:
                numerator, denominator = time_base.split("/")
                duration = float(duration_ts) * float(numerator) / float(denominator)
                break
            except (TypeError, ValueError, ZeroDivisionError):
                pass

    # Last fallback: container duration.
    if duration is None:
        raw_duration = data.get("format", {}).get("duration")
        try:
            duration = float(raw_duration)
        except (TypeError, ValueError):
            duration = 0.0

    if duration <= 0:
        raise RuntimeError("Could not determine video duration")

    return {
        "duration": duration,
        "streams": streams,
    }
