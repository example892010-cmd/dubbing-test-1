# Tamil AI Studio — hybrid bot client

This repository keeps the Telegram bot on Render Free and moves model inference to a separately hosted HTTPS AI worker.

**Input:** Hindi, English or Japanese video (worker detects language)  
**Output target:** conversational Tamil dubbed MP4  
**Maximum duration:** 60 seconds  
**Paid APIs:** none are required by this bot client  

## Important status

The Telegram-side hybrid integration is implemented: it validates incoming videos, sends them to an external worker, accepts a returned MP4, validates it, and sends it back to Telegram. The actual AI worker is a separate service and is **not included or deployed by this ZIP**. Until you deploy a compatible worker and set `AI_WORKER_URL`, the bot will safely explain that dubbing cannot start. It will never send a fake or silent result.

## Worker contract

See `worker/README.md`. The worker must expose `POST /dub` over HTTPS and accept multipart fields `file`, `source_language`, and `target_language`. It must return raw MP4 bytes (`video/mp4`) or JSON with an HTTPS `video_url`. Optional bearer authentication uses `AI_WORKER_TOKEN`.

Suggested models to benchmark on the worker: multilingual Whisper tiny (ASR), NLLB-200 distilled (translation), Kuyil (Tamil TTS), and FFmpeg (render/mix). This stack is not yet end-to-end validated. It does not promise studio-quality voices, character voice matching, or perfect preservation of background music.

## Render deployment

Build command:
```bash
pip install --no-cache-dir -r requirements.txt
```

Start command:
```bash
python main.py
```

Required Telegram environment variables:
- `API_ID`
- `API_HASH`
- `BOT_TOKEN`

Optional settings:
- `OWNER_ID` (default `0`)
- `PORT` (default `10000`)
- `MAX_VIDEO_SECONDS` (default `60`)
- `MAX_UPLOAD_MB` (default `20`)
- `AI_WORKER_URL` (HTTPS endpoint; required for dubbing)
- `AI_WORKER_TOKEN` (recommended shared secret)
- `AI_WORKER_TIMEOUT` (default `900` seconds)
- `LOG_LEVEL` (default `INFO`)

`/status` shows whether the worker URL is configured. `/health` only confirms the Telegram service is responding; it does not prove that the worker is awake.

## Free-tier note

Render Free has limited CPU/RAM and is not used for local model inference. Free external workers may sleep, queue, impose quotas or change availability. Hugging Face Inference Providers do not currently include free monthly credits for free accounts. A strict zero-cost deployment therefore cannot guarantee continuous inference or a fixed turnaround time.

## Validation

Run:
```bash
python -m compileall -q .
python -m pytest -q
```

Live Telegram and worker integration tests require your credentials and a deployed worker endpoint.
