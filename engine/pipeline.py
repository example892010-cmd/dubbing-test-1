import os
import shutil

def dubbing_readiness():
    """
    Fail-closed readiness check.

    A true value only means the operator explicitly enabled the experimental
    local engine. It does NOT certify that ASR/translation/TTS models are installed
    or that the full dubbing pipeline has passed quality tests.
    """
    if os.getenv("ENABLE_LOCAL_AI", "false").lower() != "true":
        return False, (
            "ENABLE_LOCAL_AI is false. The production-safe Render Free profile "
            "does not load large AI models."
        )
    missing = [tool for tool in ("ffmpeg", "ffprobe") if not shutil.which(tool)]
    if missing:
        return False, "Missing system tools: " + ", ".join(missing)
    return False, (
        "Experimental AI pipeline is not certified in this repository yet. "
        "Do not enable it on Render Free; model integration and end-to-end tests "
        "are still required."
    )
