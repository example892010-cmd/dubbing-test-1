from aiohttp import web
from config import settings

async def health(request):
    return web.json_response({
        "status": "ok",
        "service": "Tamil AI Studio Telegram Bot",
        "mode": "hybrid-worker-client",
        "ai_worker_configured": bool(settings.ai_worker_url),
        "max_video_seconds": settings.max_video_seconds,
        "note": "Bot health does not guarantee that the external AI worker is awake or available.",
    })
