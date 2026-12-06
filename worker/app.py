"""Experimental hybrid Tamil dubbing worker for Tamil AI Studio.

This service implements the POST /dub contract used by the Telegram bot.
It deliberately fails closed: if a model or a real dubbed track cannot be
created, it returns an HTTP error rather than the original/silent video.
"""
from __future__ import annotations

import os
import secrets
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf
import torch
import whisper
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydub import AudioSegment
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

APP_DIR = Path(__file__).resolve().parent
MAX_SECONDS = int(os.getenv("MAX_VIDEO_SECONDS", "60"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
WORKER_TOKEN = os.getenv("AI_WORKER_TOKEN", "").strip()
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "tiny")
TRANSLATION_MODEL = os.getenv("TRANSLATION_MODEL", "facebook/nllb-200-distilled-600M")
KUYIL_MODEL_DIR = Path(os.getenv("KUYIL_MODEL_DIR", "/opt/kuyil-1.4m"))

LANG_CODES = {
    "hi": ("hi", "hin_Deva"),
    "en": ("en", "eng_Latn"),
    "ja": ("ja", "jpn_Jpan"),
}
WHISPER_TO_BOT = {"hi": "hi", "en": "en", "ja": "ja"}

app = FastAPI(title="Tamil AI Studio Worker", version="0.1.0")
_model_lock = threading.Lock()
_models: dict = {}


def _run(args: list[str]) -> None:
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout)[-2500:])


def _probe(path: str) -> tuple[float, bool]:
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,duration_ts,time_base",
        "-of", "json", path,
    ], text=True)
    import json
    data = json.loads(raw)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video:
        raise ValueError("Uploaded file has no video stream")
    duration = video.get("duration")
    if duration is None and video.get("duration_ts") and video.get("time_base"):
        from fractions import Fraction
        duration = float(int(video["duration_ts"]) * Fraction(video["time_base"]))
    if duration is None:
        raise ValueError("Could not determine video duration")
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    return float(duration), has_audio


def _load_models() -> dict:
    with _model_lock:
        if _models:
            return _models
        if not KUYIL_MODEL_DIR.exists():
            raise RuntimeError(f"Kuyil model folder is missing: {KUYIL_MODEL_DIR}")
        # CPU inference keeps the worker compatible with free CPU containers.
        asr = whisper.load_model(WHISPER_MODEL, device="cpu")
        tokenizer = AutoTokenizer.from_pretrained(TRANSLATION_MODEL)
        translator = AutoModelForSeq2SeqLM.from_pretrained(
            TRANSLATION_MODEL, torch_dtype=torch.float32, low_cpu_mem_usage=True
        ).to("cpu")
        # Kuyil exposes: speak, voices = synth.load(model_dir)
        import sys
        kuyil_root = os.getenv("KUYIL_CODE_DIR", "/opt/kuyil")
        if kuyil_root not in sys.path:
            sys.path.insert(0, kuyil_root)
        import synth as kuyil_synth
        speak, voices = kuyil_synth.load(str(KUYIL_MODEL_DIR))
        _models.update(asr=asr, tokenizer=tokenizer, translator=translator, speak=speak, voices=voices)
        return _models


def _translate(text: str, source: str, models: dict) -> str:
    if not text.strip():
        return ""
    source_code = LANG_CODES[source][1]
    tokenizer = models["tokenizer"]
    tokenizer.src_lang = source_code
    encoded = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
    target_id = tokenizer.convert_tokens_to_ids("tam_Taml")
    with torch.inference_mode():
        generated = models["translator"].generate(
            **encoded, forced_bos_token_id=target_id, max_new_tokens=160,
            num_beams=2, do_sample=False,
        )
    return tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()


def _atempo_chain(factor: float) -> str:
    # factor > 1 speeds up playback. FFmpeg atempo accepts 0.5..2 per stage.
    stages = []
    while factor > 2.0:
        stages.append("atempo=2.0")
        factor /= 2.0
    while factor < 0.5:
        stages.append("atempo=0.5")
        factor /= 0.5
    stages.append(f"atempo={factor:.5f}")
    return ",".join(stages)


def _make_dub(input_path: str, output_path: str, source_language: str) -> None:
    models = _load_models()
    duration, has_audio = _probe(input_path)
    with tempfile.TemporaryDirectory(prefix="tamil_dub_") as work:
        workdir = Path(work)
        source_wav = str(workdir / "source.wav")
        _run(["ffmpeg", "-y", "-i", input_path, "-vn", "-ac", "1", "-ar", "16000", source_wav])
        audio = whisper.load_audio(source_wav)
        asr_kwargs = {"task": "transcribe", "verbose": False, "fp16": False}
        if source_language in LANG_CODES:
            asr_kwargs["language"] = LANG_CODES[source_language][0]
        result = models["asr"].transcribe(audio, **asr_kwargs)
        detected = result.get("language", "")
        if source_language == "auto":
            source_language = WHISPER_TO_BOT.get(detected, "")
        if source_language not in LANG_CODES:
            raise RuntimeError(f"Detected unsupported source language '{detected}'. Supported: Hindi, English, Japanese.")

        if has_audio:
            base = AudioSegment.from_file(input_path).set_channels(1).set_frame_rate(24000)
            # Keep some original ambience/music. This does not isolate dialogue.
            base = base - 13
        else:
            base = AudioSegment.silent(duration=int(duration * 1000), frame_rate=24000).set_channels(1)

        spoken_count = 0
        for index, segment in enumerate(result.get("segments", [])):
            original_text = (segment.get("text") or "").strip()
            start = max(0, int(float(segment.get("start", 0)) * 1000))
            end = min(int(duration * 1000), int(float(segment.get("end", 0)) * 1000))
            slot_ms = end - start
            if not original_text or slot_ms < 180:
                continue
            tamil_text = _translate(original_text, source_language, models)
            if not tamil_text:
                continue
            voice_name = "female"
            if isinstance(models.get("voices"), (list, tuple)) and voice_name not in models["voices"]:
                voice_name = models["voices"][0]
            speech = models["speak"](tamil_text, voice_name)
            speech = np.asarray(speech, dtype=np.float32).reshape(-1)
            if speech.size < 100:
                continue
            voice_path = str(workdir / f"voice_{index}.wav")
            sf.write(voice_path, speech, 16000)
            raw_voice = AudioSegment.from_wav(voice_path).set_channels(1).set_frame_rate(24000)
            raw_ms = max(1, len(raw_voice))
            # Fit speech to the source segment where practical; do not pitch-shift.
            speed = raw_ms / max(1, slot_ms)
            if speed > 1.0:
                fitted_path = str(workdir / f"voice_fit_{index}.wav")
                _run(["ffmpeg", "-y", "-i", voice_path, "-filter:a", _atempo_chain(speed), "-ar", "24000", fitted_path])
                fitted = AudioSegment.from_wav(fitted_path).set_channels(1).set_frame_rate(24000)
                if len(fitted) > slot_ms:
                    fitted = fitted[:slot_ms]
                raw_voice = fitted
            base = base.overlay(raw_voice + 1, position=start)
            spoken_count += 1

        if spoken_count == 0:
            raise RuntimeError("No speech segments could be translated and voiced; no output video was created.")
        mixed_wav = str(workdir / "mixed.wav")
        base.export(mixed_wav, format="wav")
        _run([
            "ffmpeg", "-y", "-i", input_path, "-i", mixed_wav,
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "192k", "-movflags", "+faststart", "-shortest", output_path,
        ])
        out_duration, _ = _probe(output_path)
        if out_duration <= 0 or os.path.getsize(output_path) < 1024:
            raise RuntimeError("Rendered MP4 failed validation")


@app.get("/health")
def health():
    return {"ok": True, "models_loaded": bool(_models), "max_video_seconds": MAX_SECONDS}


@app.post("/dub")
async def dub(
    file: UploadFile = File(...),
    source_language: str = Form("auto"),
    target_language: str = Form("ta"),
    authorization: Optional[str] = Header(default=None),
):
    if WORKER_TOKEN:
        expected = f"Bearer {WORKER_TOKEN}"
        if not authorization or not secrets.compare_digest(authorization, expected):
            raise HTTPException(status_code=401, detail="Invalid worker token")
    if target_language != "ta":
        raise HTTPException(status_code=400, detail="Only Tamil target language (ta) is supported")
    if source_language not in {"auto", "hi", "en", "ja"}:
        raise HTTPException(status_code=400, detail="source_language must be auto, hi, en or ja")
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in {".mp4", ".m4v", ".mov"}:
        suffix = ".mp4"
    with tempfile.TemporaryDirectory(prefix="tamil_worker_") as tmp:
        input_path = str(Path(tmp) / f"input{suffix}")
        output_path = str(Path(tmp) / "dubbed_tamil.mp4")
        size = 0
        with open(input_path, "wb") as destination:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(status_code=413, detail=f"Upload exceeds {MAX_UPLOAD_MB} MB")
                destination.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        try:
            duration, _ = _probe(input_path)
            if duration > MAX_SECONDS:
                raise HTTPException(status_code=413, detail=f"Video is {duration:.1f}s; maximum is {MAX_SECONDS}s")
            _make_dub(input_path, output_path, source_language)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Dubbing failed: {str(exc)[:900]}") from exc
        # FileResponse streams before TemporaryDirectory cleanup completes only
        # when background cleanup is attached, so copy to a named temp path.
        persistent = tempfile.NamedTemporaryFile(prefix="tamil_dubbed_", suffix=".mp4", delete=False)
        persistent.close()
        shutil.copyfile(output_path, persistent.name)
        from starlette.background import BackgroundTask
        return FileResponse(
            persistent.name, media_type="video/mp4", filename="tamil_dubbed.mp4",
            background=BackgroundTask(lambda: os.path.exists(persistent.name) and os.remove(persistent.name)),
        )
