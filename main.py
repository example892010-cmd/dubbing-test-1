# IMPORTANT: Set an event loop before importing Pyrogram.
# Pyrogram's synchronous compatibility layer may call asyncio.get_event_loop()
# during import. Newer Python versions no longer create a loop automatically.
import asyncio

_loop = asyncio.new_event_loop()
asyncio.set_event_loop(_loop)

import logging
from aiohttp import web
from pyrogram import Client
from config import settings
from bot.handlers import register_handlers
from bot.health import health

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("tamil-ai-studio")

app = Client(
    "tamil_ai_studio",
    api_id=settings.api_id,
    api_hash=settings.api_hash,
    bot_token=settings.bot_token,
    workers=2,
)

async def start_health_server():
    web_app = web.Application()
    web_app.router.add_get("/", health)
    web_app.router.add_get("/health", health)
    runner = web.AppRunner(web_app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", settings.port)
    await site.start()
    log.info("Health server listening on port %s", settings.port)
    return runner

async def main():
    register_handlers(app)
    runner = await start_health_server()
    try:
        await app.start()
        me = await app.get_me()
        log.info("Bot started as @%s", me.username)
        await asyncio.Event().wait()
    finally:
        if app.is_connected:
            await app.stop()
        await runner.cleanup()

if __name__ == "__main__":
    try:
        _loop.run_until_complete(main())
    except KeyboardInterrupt:
        log.info("Shutdown requested")
    finally:
        pending = asyncio.all_tasks(_loop)
        for task in pending:
            task.cancel()
        if pending:
            _loop.run_until_complete(
                asyncio.gather(*pending, return_exceptions=True)
            )
        asyncio.set_event_loop(None)
        _loop.close()
