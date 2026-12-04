import json
import subprocess
from unittest.mock import patch
from engine.media import probe_video

def test_probe_video_reads_duration():
    fake = subprocess.CompletedProcess(
        args=["ffprobe"], returncode=0,
        stdout=json.dumps({"format": {"duration": "12.5"}, "streams": []}),
        stderr=""
    )
    with patch("engine.media.subprocess.run", return_value=fake):
        assert probe_video("sample.mp4")["duration"] == 12.5
