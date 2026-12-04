# Tamil AI Studio

A Telegram bot foundation for a zero-paid-API Tamil dubbing project.

**Supported source-language targets:** Hindi → Tamil, English → Tamil, Japanese → Tamil  
**Initial upload limit:** 60 seconds  
**Hosting target:** Render Free Web Service  
**Monitoring:** UptimeRobot HTTP monitor

## Important capability disclosure

This repository is a runnable Telegram bot + health-check + video-validation foundation.
It is **not yet an end-to-end AI dubbing system**. It does not currently transcribe,
translate, synthesize Tamil dialogue, separate vocals, preserve music, or render a
dubbed MP4. The bot deliberately stops after validating a video rather than returning
a fake/silent output.

That limitation is intentional. Render Free currently provides 0.1 CPU and 512 MB
RAM, has an ephemeral filesystem, and spins down after 15 minutes without inbound
traffic. Whisper's smallest published model has an approximately 1 GB VRAM
requirement in its model table; Tamil TTS model weights alone can be around 90 MB
before runtime dependencies. A complete local pipeline is not a responsible
deployment target on this instance.

References:
- https://render.com/docs/free
- https://github.com/openai/whisper
- https://huggingface.co/sulabhkatiyar/indic-tiny-tts-tamil

## Features in this release

- Pyrogram Telegram bot
- `/start`, `/help`, `/status`
- `/health` HTTP endpoint for Render and UptimeRobot
- Video/document MIME validation
- FFprobe duration validation (60-second default)
- Upload-size limit (20 MB default)
- Temporary-file cleanup
- Fail-closed AI readiness check (does not pretend dubbing is implemented)
- Python 3.11 runtime declaration
- FFmpeg/FFprobe system package

## Render deployment

1. Push this folder to a new GitHub repository.
2. In Render, choose **New → Blueprint** and select the repository.
3. Confirm the service plan is **Free**.
4. Add the required Telegram values in Render:
   - `API_ID`
   - `API_HASH`
   - `BOT_TOKEN`
   - `OWNER_ID`
5. Deploy.

Equivalent commands:

**Build**
```bash
pip install --no-cache-dir -r requirements.txt
```

**Start**
```bash
python main.py
```

The health endpoint is:
```text
https://YOUR-SERVICE.onrender.com/health
```

## UptimeRobot

1. Create a free HTTP(s) monitor.
2. URL: `https://YOUR-SERVICE.onrender.com/health`
3. Monitoring interval: 5 minutes (if available on your account).
4. Alert contact: your email.

A monitor ping may reduce idle spin-down, but it does not guarantee uptime and does
not provide CPU/RAM for AI inference. Render can restart free services.

## Local setup

Requires Python 3.11 and FFmpeg/FFprobe installed on the machine.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`, then run:

```bash
python main.py
```

On Windows, activate with `.venv\\Scripts\\activate`.

## Environment variables

| Variable | Required | Default | Purpose |
|---|---:|---|---|
| `API_ID` | Yes | — | Telegram API ID |
| `API_HASH` | Yes | — | Telegram API hash |
| `BOT_TOKEN` | Yes | — | Telegram bot token |
| `OWNER_ID` | No | `0` | Owner Telegram ID |
| `PORT` | No | `10000` | Render web port |
| `MAX_VIDEO_SECONDS` | No | `60` | Maximum accepted video duration |
| `MAX_UPLOAD_MB` | No | `20` | Upload size cap |
| `ENABLE_LOCAL_AI` | No | `false` | Reserved experimental switch; does not enable a completed AI pipeline |
| `LOG_LEVEL` | No | `INFO` | Logging level |

## Current acceptance status

- [x] Python syntax and import structure
- [x] Health endpoint implementation
- [x] Telegram command handlers
- [x] Video duration validation
- [x] Temporary upload cleanup
- [ ] Live Telegram deployment test (requires your credentials)
- [ ] Hindi/English/Japanese ASR validation
- [ ] Natural Tamil translation evaluation
- [ ] Tamil voice quality evaluation
- [ ] Speaker diarization and consistent character voices
- [ ] Dialogue/background separation
- [ ] Timing and audio mastering
- [ ] Final MP4 end-to-end dubbing test

Do not advertise this release as studio dubbing until all unchecked tests pass.
