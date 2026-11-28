#!/usr/bin/env python3
"""
KIBO Studio — Vertical 9:16 Reel / TikTok / Short Generator (Apple Silicon VideoToolbox)
Turns images (client photos or AI-generated visuals) + a viral hook (ES/EN/JP) into a smooth
1080x1920 vertical video ready for Instagram Reels, TikTok, or YouTube Shorts.

Usage:
  cd ai-studio
  uv run reel_maker.py output/images/ramen_01.png --hook "El mejor Ramen de Shibuya" --out output/demo_tokyo_reel.mp4
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def make_hook_overlay(text: str, out_png: Path, width: int = 1080, height: int = 1920) -> None:
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = load_font(56)

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 44, 26
    x = (width - tw) // 2
    y = int(height * 0.16)

    rect = [x - pad_x, y - pad_y, x + tw + pad_x, y + th + pad_y]
    draw.rounded_rectangle(rect, radius=24, fill=(18, 18, 18, 210), outline=(200, 62, 43, 255), width=4)
    draw.text((x, y - bbox[1] // 2), text, font=font, fill=(255, 255, 255, 255))
    canvas.save(out_png)


def build_clip(
    image_path: Path,
    out_clip: Path,
    duration: float,
    fps: int = 30,
    hook_overlay: Path | None = None,
) -> None:
    frames = int(duration * fps)
    base_vf = (
        "scale=1280:2276:force_original_aspect_ratio=increase,"
        "crop=1280:2276,"
        f"zoompan=z='min(zoom+0.0012,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps={fps}"
    )

    if hook_overlay:
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-i",
            str(hook_overlay),
            "-filter_complex",
            f"[0:v]{base_vf}[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]",
            "-map",
            "[v]",
            "-t",
            str(duration),
            "-c:v",
            "h264_videotoolbox",
            "-b:v",
            "8M",
            "-r",
            str(fps),
            str(out_clip),
        ]
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-vf",
            f"{base_vf},format=yuv420p",
            "-t",
            str(duration),
            "-c:v",
            "h264_videotoolbox",
            "-b:v",
            "8M",
            "-r",
            str(fps),
            str(out_clip),
        ]

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a vertical 9:16 Reel/TikTok/Short from images")
    parser.add_argument("images", nargs="+", type=Path, help="1 or more input images (.png/.jpg)")
    parser.add_argument("--hook", default="", help="Optional headline text shown on the first clip (ES/EN/JP)")
    parser.add_argument("--seconds-per-slide", type=float, default=3.5, help="Duration per image in seconds (default: 3.5)")
    parser.add_argument("--audio", type=Path, default=None, help="Optional background music or voiceover MP3/M4A")
    parser.add_argument("--out", type=Path, default=Path("output/reel_vertical.mp4"), help="Output MP4 path")
    args = parser.parse_args()

    for img in args.images:
        if not img.exists():
            print(f"Error: Image not found: {img}", file=sys.stderr)
            return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        hook_png: Path | None = None
        if args.hook:
            hook_png = tmp_dir / "hook_overlay.png"
            make_hook_overlay(args.hook, hook_png)

        clip_paths: list[Path] = []
        for idx, img in enumerate(args.images):
            clip = tmp_dir / f"clip_{idx:02d}.mp4"
            print(f"[{idx + 1}/{len(args.images)}] Rendering vertical slide: {img.name}...")
            build_clip(
                img,
                clip,
                duration=args.seconds_per_slide,
                hook_overlay=hook_png if idx == 0 else None,
            )
            clip_paths.append(clip)

        concat_file = tmp_dir / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{c.resolve()}'" for c in clip_paths),
            encoding="utf-8",
        )

        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file)]
        if args.audio and args.audio.exists():
            cmd += ["-i", str(args.audio), "-c:v", "copy", "-c:a", "aac", "-shortest", str(args.out)]
        else:
            cmd += ["-c", "copy", str(args.out)]

        print("Assembling final 1080x1920 vertical Reel...")
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    print(f"\nDone! Vertical Reel ready: {args.out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
