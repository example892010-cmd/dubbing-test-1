import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    api_id: int
    api_hash: str
    bot_token: str
    owner_id: int
    port: int
    max_video_seconds: int
    max_upload_mb: int
    log_level: str
    enable_local_ai: bool

def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value

settings = Settings(
    api_id=int(_required("API_ID")),
    api_hash=_required("API_HASH"),
    bot_token=_required("BOT_TOKEN"),
    owner_id=int(os.getenv("OWNER_ID", "0")),
    port=int(os.getenv("PORT", "10000")),
    max_video_seconds=int(os.getenv("MAX_VIDEO_SECONDS", "60")),
    max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "20")),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    enable_local_ai=os.getenv("ENABLE_LOCAL_AI", "false").lower() == "true",
)
