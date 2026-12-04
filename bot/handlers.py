import os
import tempfile
import logging
from pathlib import Path
from pyrogram import filters
from pyrogram.types import Message
from config import settings
from engine.media import probe_video
from engine.pipeline import dubbing_readiness

log = logging.getLogger(__name__)

WELCOME = (
    "🎬 **Tamil AI Studio**\\n\\n"
    "Source languages planned: Hindi, English and Japanese.\\n"
    "Target: natural conversational Tamil.\\n\\n"
    "Send a video up to 60 seconds to check its format and duration.\\n"
    "⚠️ The free Render deployment is currently a bot/health service, "
    "not a full AI dubbing worker. See /status for details."
)

def register_handlers(app):
    @app.on_message(filters.command("start"))
    async def start(_, message: Message):
        await message.reply_text(WELCOME, disable_web_page_preview=True)

    @app.on_message(filters.command("help"))
    async def help_cmd(_, message: Message):
        await message.reply_text(
            "**Commands**\\n"
            "/start — Start the bot\\n"
            "/status — Show engine/deployment status\\n"
            "/help — Help\\n\\n"
            "Send an MP4 video (maximum 60 seconds)."
        )

    @app.on_message(filters.command("status"))
    async def status(_, message: Message):
        ready, reason = dubbing_readiness()
        await message.reply_text(
            f"**Bot:** online\\n"
            f"**Local AI engine:** {'ready' if ready else 'not available'}\\n"
            f"**Details:** {reason}\\n"
            f"**Maximum video duration:** {settings.max_video_seconds}s\\n"
            f"**Deployment:** Render Free"
        )

    @app.on_message(filters.video | filters.document)
    async def video_handler(_, message: Message):
        media = message.video or message.document
        if not media:
            return
        if message.document and not (media.mime_type or "").startswith("video/"):
            await message.reply_text("Please send a video file.")
            return
        size_mb = media.file_size / (1024 * 1024)
        if size_mb > settings.max_upload_mb:
            await message.reply_text(
                f"File is {size_mb:.1f} MB. Current configured limit is "
                f"{settings.max_upload_mb} MB. Please send a smaller video."
            )
            return

        status_msg = await message.reply_text("🔎 Checking video duration...")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                temp_path = tmp.name
            await message.download(file_name=temp_path)
            info = probe_video(temp_path)
            duration = info["duration"]
            if duration > settings.max_video_seconds:
                await status_msg.edit_text(
                    f"❌ Video is {duration:.1f}s. Maximum allowed is "
                    f"{settings.max_video_seconds}s."
                )
                return

            ready, reason = dubbing_readiness()
            if not ready:
                await status_msg.edit_text(
                    "✅ Video check passed ({:.1f}s).\\n\\n"
                    "❌ Dubbing was not started.\\n"
                    "{}\\n\\n"
                    "Render Free cannot host the complete speech-recognition, "
                    "translation and neural voice pipeline within its 512 MB RAM "
                    "and 0.1 CPU allocation. This build will not send fake or "
                    "silent dubbed videos.".format(duration, reason)
                )
                return

            await status_msg.edit_text(
                "The local AI engine is enabled, but this release does not yet "
                "include a validated end-to-end model bundle. Processing stopped safely."
            )
        except Exception as exc:
            log.exception("Video validation failed")
            await status_msg.edit_text(f"Could not inspect this video: {exc}")
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
