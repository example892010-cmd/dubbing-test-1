import os
import tempfile
import logging
from pyrogram import filters
from pyrogram.types import Message
from config import settings
from engine.media import probe_video, validate_mp4
from engine.pipeline import dubbing_readiness, dub_video, DubbingError

log = logging.getLogger(__name__)

WELCOME = (
    "🎬 **Tamil AI Studio**\n\n"
    "Source languages: Hindi, English and Japanese.\n"
    "Target: conversational Tamil.\n\n"
    "Send an MP4 video up to 60 seconds to start dubbing.\n"
    "The Telegram bot runs on Render; AI processing is handled by the configured external worker."
)


def register_handlers(app):
    @app.on_message(filters.command("start"))
    async def start(_, message: Message):
        await message.reply_text(WELCOME, disable_web_page_preview=True)

    @app.on_message(filters.command("help"))
    async def help_cmd(_, message: Message):
        await message.reply_text(
            "**Commands**\n"
            "/start — Start the bot\n"
            "/status — Show bot and AI worker status\n"
            "/help — Help\n\n"
            "Send an MP4 video (maximum 60 seconds). The worker detects Hindi, English or Japanese unless configured otherwise."
        )

    @app.on_message(filters.command("status"))
    async def status(_, message: Message):
        ready, reason = dubbing_readiness()
        await message.reply_text(
            f"**Bot:** online\n"
            f"**Hybrid AI worker:** {'configured' if ready else 'not configured'}\n"
            f"**Details:** {reason}\n"
            f"**Maximum video duration:** {settings.max_video_seconds}s\n"
            f"**Hosting:** Render Free + external worker"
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
        input_path = output_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                input_path = tmp.name
            with tempfile.NamedTemporaryFile(suffix="_tamil.mp4", delete=False) as tmp:
                output_path = tmp.name
            await message.download(file_name=input_path)
            info = probe_video(input_path)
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
                    f"✅ Video check passed ({duration:.1f}s).\n\n"
                    "❌ Dubbing was not started.\n"
                    f"{reason}\n\n"
                    "Configure the separate free/hybrid AI worker first. No fake or silent output will be sent."
                )
                return

            await status_msg.edit_text(
                f"✅ Video check passed ({duration:.1f}s).\n"
                "⏳ Sending to the AI worker for Tamil dubbing. This may take a while..."
            )
            await dub_video(input_path, output_path, source_language="auto")
            dubbed_info = validate_mp4(output_path, settings.max_video_seconds)
            await message.reply_video(
                video=output_path,
                caption=(
                    "🎬 **Tamil dubbing completed**\n"
                    f"Duration: {dubbed_info['duration']:.1f}s\n"
                    "Target language: Tamil"
                ),
                supports_streaming=True,
            )
            await status_msg.edit_text("✅ Your dubbed Tamil video has been sent.")
        except DubbingError as exc:
            log.warning("Dubbing worker error: %s", exc)
            await status_msg.edit_text(f"❌ Dubbing could not be completed.\n\n{exc}")
        except Exception as exc:
            log.exception("Video processing failed")
            await status_msg.edit_text(f"❌ Could not process this video: {exc}")
        finally:
            for path in (input_path, output_path):
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except OSError:
                        log.warning("Could not remove temporary file: %s", path)
