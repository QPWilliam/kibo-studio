#!/usr/bin/env python3
"""
KIBO Studio — Viral Multi-Scene Short / Reel Producer v2 (CapCut Style, Apple Silicon)
Features:
  - Ultra-natural neural voices via edge-tts (ES / EN / JP) with millisecond word timings
  - CapCut / Hormozi-style dynamic word-by-word animated captions (active word highlight + stroke)
  - Supports BOTH images (smooth Ken Burns zoom) AND video clips (.mp4/.mov from ComfyUI or phone)
  - Hardware-accelerated 1080x1920 encoding via Apple VideoToolbox

Usage:
  cd ai-studio
  uv run short_producer.py storyboards/short01_matcha_es.json --out output/short01_matcha_v2_es.mp4
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import cv2
import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}

FONT_BOLD_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]

FONT_REG_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    )
    return float(out.strip())


async def _synth_edge_tts_async(text: str, voice: str, rate: str, out_mp3: Path) -> list[dict]:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, boundary="WordBoundary")
    words: list[dict] = []
    with out_mp3.open("wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append({"word": chunk["text"], "start": start_s, "end": start_s + dur_s})
    return words


def synth_neural_voice(text: str, voice: str, rate: str, out_mp3: Path) -> tuple[float, list[dict]]:
    words = asyncio.run(_synth_edge_tts_async(text, voice, rate, out_mp3))
    dur = ffprobe_duration(out_mp3)
    # Fallback evenly distributed timings if a voice doesn't emit WordBoundary
    if not words and text.strip():
        toks = text.strip().split()
        step = dur / max(1, len(toks))
        words = [{"word": w, "start": i * step, "end": (i + 1) * step} for i, w in enumerate(toks)]
    return dur, words


def make_header_overlay(
    headline: str,
    badge: str,
    out_png: Path,
    width: int = 1080,
    height: int = 1920,
) -> None:
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Top & bottom readability scrims
    for y in range(0, 460):
        alpha = int(170 * (1 - y / 460))
        draw.line([(0, y), (width, y)], fill=(10, 10, 10, alpha))
    for y in range(height - 700, height):
        progress = (y - (height - 700)) / 700
        alpha = int(205 * progress)
        draw.line([(0, y), (width, y)], fill=(10, 10, 10, alpha))

    badge_font = load_font(FONT_BOLD_CANDIDATES, 32)
    head_font = load_font(FONT_BOLD_CANDIDATES, 58)

    if badge:
        bb = draw.textbbox((0, 0), badge, font=badge_font)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        bx = (width - bw) // 2
        by = 150
        draw.rounded_rectangle(
            [bx - 28, by - 14, bx + bw + 28, by + bh + 18],
            radius=999,
            fill=(200, 62, 43, 240),
        )
        draw.text((bx, by - bb[1] // 2), badge, font=badge_font, fill=(255, 255, 255, 255))

    if headline:
        lines = textwrap.wrap(headline, width=22)
        y_cursor = 245
        for line in lines:
            lb = draw.textbbox((0, 0), line, font=head_font)
            lw, lh = lb[2] - lb[0], lb[3] - lb[1]
            lx = (width - lw) // 2
            draw.text(
                (lx, y_cursor),
                line,
                font=head_font,
                fill=(255, 255, 255, 255),
                stroke_width=5,
                stroke_fill=(0, 0, 0, 220),
            )
            y_cursor += lh + 20

    canvas.save(out_png)


def render_karaoke_strip(words_chunk: list[str], active_idx: int, width: int = 1080, strip_h: int = 340) -> tuple[np.ndarray, np.ndarray]:
    """Render a CapCut-style bold caption strip with active word pill highlight."""
    canvas = Image.new("RGBA", (width, strip_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = load_font(FONT_BOLD_CANDIDATES, 66)

    display_words = [w.upper() for w in words_chunk]
    space_w = 22
    widths = []
    heights = []
    for w in display_words:
        bb = draw.textbbox((0, 0), w, font=font, stroke_width=8)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])

    # Split into 2 lines if wider than 920px
    lines: list[list[int]] = [[]]
    cur_w = 0
    for idx, w_px in enumerate(widths):
        if lines[-1] and cur_w + space_w + w_px > 920:
            lines.append([idx])
            cur_w = w_px
        else:
            lines[-1].append(idx)
            cur_w += (space_w if len(lines[-1]) > 1 else 0) + w_px

    line_h = max(heights, default=70) + 28
    total_h = len(lines) * line_h
    y_start = (strip_h - total_h) // 2

    for row_idx, word_indices in enumerate(lines):
        row_w = sum(widths[i] for i in word_indices) + space_w * max(0, len(word_indices) - 1)
        x = (width - row_w) // 2
        y = y_start + row_idx * line_h

        for i in word_indices:
            txt = display_words[i]
            w_px = widths[i]
            h_px = heights[i]
            if i == active_idx:
                draw.rounded_rectangle(
                    [x - 16, y - 10, x + w_px + 16, y + h_px + 16],
                    radius=18,
                    fill=(200, 62, 43, 240),
                )
                fill_color = (255, 224, 71, 255)  # vibrant viral gold
            else:
                fill_color = (255, 255, 255, 255)

            draw.text(
                (x, y),
                txt,
                font=font,
                fill=fill_color,
                stroke_width=8,
                stroke_fill=(0, 0, 0, 245),
            )
            x += w_px + space_w

    rgba = np.array(canvas)
    bgr = rgba[:, :, [2, 1, 0]].astype(np.float32)
    alpha = (rgba[:, :, 3:4].astype(np.float32)) / 255.0
    return bgr, alpha


def build_base_scene_video(
    media_path: Path,
    header_png: Path,
    out_clip: Path,
    duration: float,
    fps: int = 30,
) -> None:
    frames = max(1, int(round(duration * fps)))
    is_video = media_path.suffix.lower() in VIDEO_EXTS

    if is_video:
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"fps={fps}"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(media_path),
            "-i",
            str(header_png),
            "-filter_complex",
            f"[0:v]{vf}[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            f"{duration:.2f}",
            "-c:v",
            "h264_videotoolbox",
            "-b:v",
            "9M",
            "-r",
            str(fps),
            str(out_clip),
        ]
    else:
        vf = (
            "scale=1280:2276:force_original_aspect_ratio=increase,"
            "crop=1280:2276,"
            f"zoompan=z='min(zoom+0.0012,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(media_path),
            "-i",
            str(header_png),
            "-filter_complex",
            f"[0:v]{vf}[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            f"{duration:.2f}",
            "-c:v",
            "h264_videotoolbox",
            "-b:v",
            "9M",
            "-r",
            str(fps),
            str(out_clip),
        ]

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def burn_karaoke_captions(
    base_video: Path,
    audio_path: Path | None,
    word_events: list[dict],
    out_mp4: Path,
    fps: int = 30,
) -> None:
    """Composite crisp word-by-word CapCut captions onto the 1080x1920 video."""
    # Group words into 3-word punchy viral chunks
    chunks: list[list[dict]] = []
    for i in range(0, len(word_events), 3):
        chunks.append(word_events[i : i + 3])

    # Pre-render one RGBA strip per word event
    strip_y = 1220
    strip_h = 340
    timeline: list[tuple[float, float, np.ndarray, np.ndarray]] = []
    for chunk in chunks:
        chunk_words = [w["word"] for w in chunk]
        for idx, w in enumerate(chunk):
            bgr, alpha = render_karaoke_strip(chunk_words, idx, width=1080, strip_h=strip_h)
            end_t = chunk[idx + 1]["start"] if idx + 1 < len(chunk) else w["end"] + 0.18
            timeline.append((w["start"], end_t, bgr, alpha))

    cap = cv2.VideoCapture(str(base_video))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    if audio_path and audio_path.exists():
        ffmpeg_cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    ffmpeg_cmd += [
        "-c:v",
        "h264_videotoolbox",
        "-b:v",
        "9M",
        "-pix_fmt",
        "yuv420p",
        str(out_mp4),
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    frame_idx = 0
    tl_idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = frame_idx / fps
        while tl_idx < len(timeline) and timeline[tl_idx][1] < t:
            tl_idx += 1
        if tl_idx < len(timeline):
            st, en, ov_bgr, ov_alpha = timeline[tl_idx]
            if st <= t <= en:
                roi = frame[strip_y : strip_y + strip_h, :, :].astype(np.float32)
                blended = roi * (1.0 - ov_alpha) + ov_bgr * ov_alpha
                frame[strip_y : strip_y + strip_h, :, :] = blended.astype(np.uint8)
        proc.stdin.write(frame.tobytes())
        frame_idx += 1

    cap.release()
    proc.stdin.close()
    _, err = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg karaoke export failed:\n{err.decode('utf-8', errors='ignore')}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Produce a CapCut-style vertical Short/Reel MP4 with neural TTS")
    parser.add_argument("storyboard", type=Path, help="Path to storyboard JSON file")
    parser.add_argument("--out", type=Path, required=True, help="Output MP4 path")
    parser.add_argument("--no-voice", action="store_true", help="Export silent visual cut for trending platform music")
    args = parser.parse_args()

    spec = json.loads(args.storyboard.read_text(encoding="utf-8"))
    scenes = spec.get("scenes", [])
    if not scenes:
        print("Error: storyboard has no scenes", file=sys.stderr)
        return 1

    base_dir = args.storyboard.parent
    args.out.parent.mkdir(parents=True, exist_ok=True)

    voice = spec.get("neural_voice", "es-MX-JorgeNeural")
    rate = spec.get("neural_rate", "+8%")
    use_voice = (not args.no_voice) and bool(spec.get("enable_voice", True))

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        clip_paths: list[Path] = []
        audio_tracks: list[Path] = []
        all_words: list[dict] = []
        t_offset = 0.0

        for idx, sc in enumerate(scenes):
            media_path = Path(sc.get("video") or sc["image"])
            if not media_path.is_absolute():
                media_path = (base_dir / media_path).resolve()
            if not media_path.exists():
                print(f"Error: missing media file: {media_path}", file=sys.stderr)
                return 1

            duration = float(sc.get("duration", 4.5))
            scene_words: list[dict] = []
            vo_path: Path | None = None

            if use_voice and sc.get("narration"):
                vo_path = tmp_dir / f"vo_{idx:02d}.mp3"
                vo_dur, scene_words = synth_neural_voice(sc["narration"], voice, rate, vo_path)
                duration = max(duration, vo_dur + 0.35)

            header_png = tmp_dir / f"hd_{idx:02d}.png"
            make_header_overlay(
                headline=sc.get("headline", ""),
                badge=sc.get("badge", ""),
                out_png=header_png,
            )
            clip_path = tmp_dir / f"clip_{idx:02d}.mp4"
            print(f"[{idx + 1}/{len(scenes)}] Rendering scene {media_path.name} ({duration:.1f}s)...")
            build_base_scene_video(media_path, header_png, clip_path, duration=duration)
            clip_paths.append(clip_path)

            actual_dur = ffprobe_duration(clip_path)
            if vo_path:
                padded_vo = tmp_dir / f"vo_pad_{idx:02d}.m4a"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-i",
                        str(vo_path),
                        "-af",
                        f"apad=whole_dur={actual_dur:.2f}",
                        "-t",
                        f"{actual_dur:.2f}",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "192k",
                        str(padded_vo),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                audio_tracks.append(padded_vo)
                for w in scene_words:
                    all_words.append(
                        {
                            "word": w["word"],
                            "start": w["start"] + t_offset,
                            "end": w["end"] + t_offset,
                        }
                    )
            t_offset += actual_dur

        v_list = tmp_dir / "vlist.txt"
        v_list.write_text("\n".join(f"file '{c.resolve()}'" for c in clip_paths), encoding="utf-8")
        stitched_video = tmp_dir / "stitched.mp4"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(v_list), "-c", "copy", str(stitched_video)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )

        if use_voice and audio_tracks:
            a_list = tmp_dir / "alist.txt"
            a_list.write_text("\n".join(f"file '{a.resolve()}'" for a in audio_tracks), encoding="utf-8")
            merged_audio = tmp_dir / "voice_full.m4a"
            subprocess.run(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(a_list), "-c", "copy", str(merged_audio)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            print("Burning CapCut-style word-by-word animated captions...")
            burn_karaoke_captions(stitched_video, merged_audio, all_words, args.out)
        else:
            subprocess.run(["cp", str(stitched_video), str(args.out)], check=True)

    print(f"\nShort v2 ready: {args.out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
