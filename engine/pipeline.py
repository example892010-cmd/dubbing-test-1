"""Hybrid dubbing client. Heavy inference runs on a separately hosted AI worker.

Worker contract:
  POST {AI_WORKER_URL}/dub
  multipart fields: file (video), source_language (auto|hi|en|ja), target_language (ta)
  optional Authorization: Bearer <AI_WORKER_TOKEN>
  success: raw MP4 bytes (video/mp4) OR JSON {"video_url": "https://..."}

The worker must return a real, playable dubbed MP4. No silent/fallback video is sent.
"""
import asyncio
import os
from urllib.parse import urljoin

import aiohttp

from config import settings


class DubbingError(RuntimeError):
    pass


def dubbing_readiness():
    if not settings.ai_worker_url:
        return False, "AI_WORKER_URL is not configured. The external AI worker is not connected yet."
    if not settings.ai_worker_url.startswith("https://"):
        return False, "AI_WORKER_URL must use HTTPS."
    return True, "Hybrid AI worker URL is configured; availability is checked when a job starts."


async def dub_video(input_path: str, output_path: str, source_language: str = "auto") -> dict:
    ready, reason = dubbing_readiness()
    if not ready:
        raise DubbingError(reason)

    timeout = aiohttp.ClientTimeout(total=settings.ai_worker_timeout, connect=30, sock_read=settings.ai_worker_timeout)
    headers = {}
    if settings.ai_worker_token:
        headers["Authorization"] = f"Bearer {settings.ai_worker_token}"

    form = aiohttp.FormData()
    form.add_field("source_language", source_language)
    form.add_field("target_language", "ta")
    with open(input_path, "rb") as video_file:
        form.add_field(
            "file", video_file,
            filename=os.path.basename(input_path),
            content_type="video/mp4",
        )
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    f"{settings.ai_worker_url}/dub", data=form, headers=headers
                ) as response:
                    if response.status != 200:
                        detail = (await response.text())[:1200]
                        raise DubbingError(f"AI worker returned HTTP {response.status}: {detail}")
                    content_type = response.headers.get("Content-Type", "").lower()
                    if "video/mp4" in content_type or "application/octet-stream" in content_type:
                        with open(output_path, "wb") as out:
                            async for chunk in response.content.iter_chunked(1024 * 256):
                                out.write(chunk)
                    elif "application/json" in content_type:
                        payload = await response.json()
                        video_url = payload.get("video_url")
                        if not video_url:
                            raise DubbingError("AI worker JSON response did not contain video_url")
                        # Do not allow a worker to redirect downloads to non-HTTPS URLs.
                        if not video_url.startswith("https://"):
                            raise DubbingError("AI worker returned a non-HTTPS video URL")
                        async with session.get(video_url) as download:
                            if download.status != 200:
                                raise DubbingError(f"Dubbed video download failed: HTTP {download.status}")
                            with open(output_path, "wb") as out:
                                async for chunk in download.content.iter_chunked(256 * 1024):
                                    out.write(chunk)
                    else:
                        detail = (await response.text())[:500]
                        raise DubbingError(f"AI worker returned an unsupported response: {content_type} {detail}")
        except asyncio.TimeoutError as exc:
            raise DubbingError("AI worker timed out. It may be waking from sleep or processing slowly.") from exc
        except aiohttp.ClientError as exc:
            raise DubbingError(f"Could not connect to AI worker: {exc}") from exc

    if not os.path.exists(output_path) or os.path.getsize(output_path) < 1024:
        raise DubbingError("AI worker returned an empty or invalid video file")
    return {"output_path": output_path, "size_bytes": os.path.getsize(output_path)}
