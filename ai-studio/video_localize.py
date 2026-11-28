#!/usr/bin/env python3
"""
KIBO Studio — Local Multilingual Video & Audio Localization Engine
Powered by Apple Silicon MLX (mlx-whisper) + Local Ollama (qwen3.6) + FFmpeg VideoToolbox.

Usage:
  uv run --python 3.12 video_localize.py path/to/video.mp4 --langs es en ja --burn es
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/chat"
LANG_NAMES = {
    "es": "Spanish (natural, modern, clear)",
    "en": "English (natural, engaging, idiomatic)",
    "ja": "Japanese (natural, polite, subtitle-friendly)",
}


def format_timestamp(seconds: float) -> str:
    ms = int(round((seconds - int(seconds)) * 1000))
    total_s = int(seconds)
    hrs = total_s // 3600
    mins = (total_s % 3600) // 60
    secs = total_s % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt(segments: list[dict], out_path: Path) -> None:
    lines: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        start = format_timestamp(float(seg["start"]))
        end = format_timestamp(float(seg["end"]))
        text = seg["text"].strip()
        lines.append(f"{idx}\n{start} --> {end}\n{text}\n")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def transcribe_local(media_path: Path, whisper_model: str) -> tuple[str, list[dict]]:
    import mlx_whisper  # type: ignore

    print(f"[1/3] Transcribing on Apple Silicon GPU ({whisper_model})...")
    result = mlx_whisper.transcribe(
        str(media_path),
        path_or_hf_repo=whisper_model,
        verbose=False,
    )
    detected_lang = result.get("language", "unknown")
    segments = [
        {"start": s["start"], "end": s["end"], "text": s["text"].strip()}
        for s in result.get("segments", [])
        if s.get("text", "").strip()
    ]
    print(f"      Detected language: {detected_lang} | Segments: {len(segments)}")
    return detected_lang, segments


def call_ollama(model: str, system_prompt: str, user_prompt: str) -> str:
    payload = json.dumps(
        {
            "model": model,
            "stream": False,
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["message"]["content"].strip()


def translate_segments(
    segments: list[dict],
    target_lang: str,
    ollama_model: str,
    batch_size: int = 20,
) -> list[dict]:
    lang_label = LANG_NAMES.get(target_lang, target_lang)
    system_prompt = (
        f"You are an expert subtitle translator specializing in {lang_label}. "
        "You receive a JSON array of subtitle strings and MUST return ONLY a valid JSON array "
        "of translated strings with the EXACT same length and order. "
        "Keep subtitles concise, natural, and easy to read on screen. No markdown fences, no commentary."
    )

    translated_segments: list[dict] = []
    for i in range(0, len(segments), batch_size):
        batch = segments[i : i + batch_size]
        texts = [s["text"] for s in batch]
        raw = call_ollama(
            ollama_model,
            system_prompt,
            json.dumps(texts, ensure_ascii=False),
        )
        # Strip accidental markdown code fences if present
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1]
            if cleaned.endswith("```"):
                cleaned = cleaned.rsplit("```", 1)[0]
        try:
            translated_texts = json.loads(cleaned)
            if not isinstance(translated_texts, list) or len(translated_texts) != len(batch):
                raise ValueError("Mismatched translation batch length")
        except Exception:
            # Fallback: translate line-by-line if batch JSON wasn't exact
            translated_texts = []
            for t in texts:
                one = call_ollama(
                    ollama_model,
                    f"Translate this subtitle line into {lang_label}. Return ONLY the translated text.",
                    t,
                )
                translated_texts.append(one.strip())

        for seg, tr in zip(batch, translated_texts):
            translated_segments.append(
                {"start": seg["start"], "end": seg["end"], "text": str(tr).strip()}
            )
    return translated_segments


def burn_subtitles(video_path: Path, srt_path: Path, out_video: Path) -> None:
    print(f"[3/3] Burning subtitles into video with Apple VideoToolbox hardware encoding...")
    escaped_srt = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
    style = (
        "FontName=Helvetica Neue,FontSize=20,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BackColour=&H80000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=32"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vf",
        f"subtitles='{escaped_srt}':force_style='{style}'",
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "8M",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out_video),
    ]
    subprocess.run(cmd, check=True)
    print(f"      Saved subtitled video: {out_video}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Local Apple Silicon Video/Audio Localization Pipeline (ES / EN / JP)"
    )
    parser.add_argument("input", type=Path, help="Path to input video or audio file")
    parser.add_argument(
        "--langs",
        nargs="+",
        default=["es", "en", "ja"],
        help="Target subtitle languages (default: es en ja)",
    )
    parser.add_argument(
        "--whisper-model",
        default="mlx-community/whisper-large-v3-turbo",
        help="MLX Whisper model repo",
    )
    parser.add_argument(
        "--ollama-model",
        default="qwen3.6:latest",
        help="Local Ollama model for translation (default: qwen3.6:latest)",
    )
    parser.add_argument(
        "--burn",
        default=None,
        help="Optional language code (e.g. es, en, ja) to burn into an output MP4",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("output"),
        help="Directory for generated SRT and video files",
    )
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.input.stem

    detected_lang, segments = transcribe_local(args.input, args.whisper_model)
    orig_srt = args.out_dir / f"{stem}_original_{detected_lang}.srt"
    write_srt(segments, orig_srt)
    print(f"      Saved original SRT: {orig_srt}")

    generated_srts: dict[str, Path] = {detected_lang: orig_srt}

    print(f"[2/3] Translating locally with Ollama ({args.ollama_model})...")
    for lang in args.langs:
        if lang == detected_lang:
            target_srt = args.out_dir / f"{stem}_{lang}.srt"
            write_srt(segments, target_srt)
            generated_srts[lang] = target_srt
            print(f"      Saved {lang.upper()} SRT (source match): {target_srt}")
            continue
        print(f"      Translating -> {lang.upper()}...")
        translated = translate_segments(segments, lang, args.ollama_model)
        target_srt = args.out_dir / f"{stem}_{lang}.srt"
        write_srt(translated, target_srt)
        generated_srts[lang] = target_srt
        print(f"      Saved {lang.upper()} SRT: {target_srt}")

    if args.burn:
        if args.burn not in generated_srts:
            print(f"Error: --burn '{args.burn}' is not in generated languages {list(generated_srts)}", file=sys.stderr)
            return 1
        out_mp4 = args.out_dir / f"{stem}_sub_{args.burn}.mp4"
        burn_subtitles(args.input, generated_srts[args.burn], out_mp4)

    print("\nDone! All files are ready in:", args.out_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
