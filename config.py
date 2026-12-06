import os
from dataclasses import dataclass


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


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
    ai_worker_url: str
    ai_worker_token: str
    ai_worker_timeout: int


settings = Settings(
    api_id=int(_required("API_ID")),
    api_hash=_required("API_HASH"),
    bot_token=_required("BOT_TOKEN"),
    owner_id=int(os.getenv("OWNER_ID", "0")),
    port=int(os.getenv("PORT", "10000")),
    max_video_seconds=int(os.getenv("MAX_VIDEO_SECONDS", "60")),
    max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "20")),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    ai_worker_url=os.getenv("AI_WORKER_URL", "").strip().rstrip("/"),
    ai_worker_token=os.getenv("AI_WORKER_TOKEN", "").strip(),
    ai_worker_timeout=int(os.getenv("AI_WORKER_TIMEOUT", "900")),
)
