# External AI worker contract (hybrid mode)

The Render bot is now a thin Telegram client. It does **not** load AI models. It expects a separately hosted HTTPS service implementing:

`POST /dub` (multipart/form-data)

Fields:
- `file`: uploaded MP4 video
- `source_language`: `auto` (or `hi`, `en`, `ja`)
- `target_language`: `ta`

Optional header: `Authorization: Bearer <AI_WORKER_TOKEN>`.

Successful response must be either:
- raw playable MP4 bytes with `Content-Type: video/mp4`, or
- JSON `{"video_url":"https://..."}` pointing to a temporary HTTPS MP4 download.

Errors should use a non-200 status and a short human-readable response body. The worker must not return the original video or a silent placeholder as a successful dub.

## Model direction

A candidate pipeline to benchmark on a free GPU/CPU worker is multilingual Whisper tiny for Hindi/English/Japanese ASR, NLLB-200 distilled for translation into Tamil, Kuyil for Tamil TTS, and FFmpeg for timing/mixing/rendering. These are candidates, not a tested combination. In particular, NLLB and TTS runtime requirements and Japanese-to-Tamil translation quality need real tests. Kuyil's published repository describes a small Tamil/Tanglish TTS model, but its own README notes remaining limitations and the released weights have CC BY 4.0 terms; retain attribution and notices.

## Free hosting caveat

There is no guaranteed unlimited free hosted inference API. Hugging Face Inference Providers currently lists no included credits for free accounts. Hugging Face Spaces' free compute can sleep and may have account/creation restrictions. Do not configure a paid hardware tier or paid inference provider if the zero-budget requirement is strict.

The Render service can be deployed now, but actual dubbing will remain unavailable until a compatible worker is deployed and `AI_WORKER_URL` is set. `AI_WORKER_TOKEN` is optional but recommended. The worker endpoint itself is not included as a falsely working stub in this repository.
