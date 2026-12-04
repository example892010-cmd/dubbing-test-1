from aiohttp import web
from config import settings

async def health(request):
    return web.json_response({
        "status": "ok",
        "service": "Tamil AI Studio Telegram Bot",
        "mode": "bot-shell",
        "local_ai_enabled": settings.enable_local_ai,
        "max_video_seconds": settings.max_video_seconds,
        "note": "Health check only; it does not indicate that AI dubbing is available."
    })
