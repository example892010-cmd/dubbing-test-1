import json
import subprocess
from unittest.mock import patch
import pytest
from engine.media import probe_video


def test_probe_video_prefers_video_stream_duration():
    fake = subprocess.CompletedProcess(
        args=["ffprobe"], returncode=0,
        stdout=json.dumps({
            "format": {"duration": "60.3"},
            "streams": [
                {"codec_type": "video", "duration": "59.0", "width": 1280, "height": 720},
                {"codec_type": "audio", "duration": "60.3"},
            ],
        }), stderr=""
    )
    with patch("engine.media.subprocess.run", return_value=fake):
        assert probe_video("sample.mp4")["duration"] == 59.0


def test_probe_video_uses_duration_ts_fallback():
    fake = subprocess.CompletedProcess(
        args=["ffprobe"], returncode=0,
        stdout=json.dumps({
            "format": {"duration": "61"},
            "streams": [{"codec_type": "video", "duration_ts": 90000, "time_base": "1/90000"}],
        }), stderr=""
    )
    with patch("engine.media.subprocess.run", return_value=fake):
        assert probe_video("sample.mp4")["duration"] == 1.0


def test_probe_video_rejects_audio_only():
    fake = subprocess.CompletedProcess(
        args=["ffprobe"], returncode=0,
        stdout=json.dumps({"format": {"duration": "10"}, "streams": [{"codec_type": "audio"}]}), stderr=""
    )
    with patch("engine.media.subprocess.run", return_value=fake):
        with pytest.raises(RuntimeError, match="no video stream"):
            probe_video("audio.mp3")
