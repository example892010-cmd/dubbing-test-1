# Tamil AI Studio — separate AI worker (edited/new files only)

This folder is a separate worker service for the existing Telegram bot. It implements the exact `POST /dub` contract expected by the bot in the previous edited-files ZIP.

## Important limitations — read before deploying

- This is an **experimental CPU inference worker**, not a verified production service. The Python code can be syntax-checked here, but model downloads, Kuyil runtime integration and real Hindi/English/Japanese sample videos have not been run in this environment.
- The NLLB-200 distilled 600M model is published under **CC BY-NC 4.0**. Do not use that model for commercial purposes unless you have separate permission or replace it with a suitably licensed translation model.
- Whisper tiny is multilingual and supports Hindi, English and Japanese, but tiny can miss words, especially with music/noisy audio.
- Kuyil 1.4M is a small Tamil TTS model, but its model card says it was trained on literary Tamil and that conversational naturalness has not yet been rated. It has two synthetic voices; this worker currently uses the female voice.
- This first worker lowers the original audio and overlays Tamil speech. It does **not** isolate dialogue from music/SFX, preserve original background music cleanly, or create character-specific voices. Segment timing is approximate.
- Free CPU hosting may sleep, be slow, run out of memory/disk, or impose quotas. Zero-cost uptime and successful processing cannot be guaranteed.

## Deploy as a Hugging Face Space

1. Create a new Hugging Face Space and choose **Docker** SDK.
2. Select free CPU hardware only. Do not select a paid tier if you require zero cost.
3. Upload these files (`app.py`, `Dockerfile`, `requirements.txt`) to the Space repository.
4. In Space Settings → Variables and secrets, add `AI_WORKER_TOKEN` with a long random secret. Use the exact same value in your Render bot's `AI_WORKER_TOKEN`.
5. Wait for the Docker build and model download. The NLLB model is large; the initial build/startup can take a long time and may exceed free disk or memory limits.
6. The worker URL is `https://<your-space-subdomain>.hf.space` (copy the actual embed/API URL shown by your Space).
7. In Render, set `AI_WORKER_URL` to that HTTPS base URL and `AI_WORKER_TOKEN` to the same secret. Redeploy the bot.

## Worker API

- `GET /health` reports whether model weights have been loaded.
- `POST /dub` accepts multipart fields `file`, `source_language` (`auto`, `hi`, `en`, `ja`) and `target_language` (`ta`).
- Successful response is an MP4 byte stream, matching the Telegram bot's current client.

## Local validation

Install FFmpeg, CPU PyTorch, and Python dependencies, then install Kuyil using its official repository instructions. Set `KUYIL_CODE_DIR` and `KUYIL_MODEL_DIR` accordingly. Start with:

```bash
uvicorn app:app --host 0.0.0.0 --port 7860
```

This package is only the worker files. Do not extract it over the Render bot repository; upload it to a separate Docker Space.

## Model attribution

- Whisper: OpenAI Whisper project/model, follow its model card and repository notices.
- NLLB-200 distilled 600M: Meta AI, CC BY-NC 4.0; attribution and non-commercial restrictions apply.
- Kuyil 1.4M: Zhagaram Labs; weights CC BY 4.0. Also retain the IIT Madras IndicTTS and PiVo/FARGAN notices shipped with the model.
