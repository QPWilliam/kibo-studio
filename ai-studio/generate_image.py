#!/usr/bin/env python3
"""
KIBO Studio — Local Commercial Image Generator (Apple Silicon MLX)
Uses your M5 Pro 48GB unified memory to generate studio-grade photos for client websites,
menus, and vertical Reels with zero API fees.

Default engine: z-image-turbo (open-access, photorealistic, ultra-fast on Apple Silicon).

Usage:
  uv run generate_image.py "tonkotsu ramen bowl with chashu pork and soft egg" --preset food
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PRESETS = {
    "food": (
        "Commercial Michelin-grade food photography of {prompt}, "
        "editorial 45-degree angle, natural warm window lighting, subtle steam, "
        "artisan ceramic tableware on dark slate surface, shallow depth of field, 85mm lens, crisp textures, no text"
    ),
    "product": (
        "High-end minimalist commercial product photography of {prompt}, "
        "soft diffused studio lighting, clean warm stone pedestal, subtle shadows, "
        "luxury editorial aesthetic, sharp focus, ultra-detailed, no text, no watermark"
    ),
    "hero": (
        "Ultra-clean architectural editorial hero photograph of {prompt}, "
        "cinematic warm natural light, refined minimalist Japanese-modern interior design, "
        "spacious composition with clean negative space, magazine cover quality, no text"
    ),
    "social": (
        "Vibrant lifestyle commercial photograph of {prompt}, "
        "authentic Tokyo cafe atmosphere, golden hour light, crisp focus, inviting mood, "
        "shot on Leica Q3, high visual appeal, no text"
    ),
    "raw": "{prompt}",
}

ENGINES = {
    "z-image-turbo": ("mflux-generate-z-image-turbo", None, 9),
    "z-image": ("mflux-generate-z-image", None, 20),
    "flux2": ("mflux-generate-flux2", "flux2-klein-9b", 4),
    "schnell": ("mflux-generate", "schnell", 4),
    "dev": ("mflux-generate", "dev", 20),
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate commercial images locally on Apple Silicon MLX")
    parser.add_argument("prompt", help="Subject description in English")
    parser.add_argument("--preset", choices=list(PRESETS.keys()), default="food", help="Commercial style preset")
    parser.add_argument(
        "--model",
        choices=list(ENGINES.keys()),
        default="z-image-turbo",
        help="Local MLX image engine (default: z-image-turbo — open-access, fast & photorealistic)",
    )
    parser.add_argument("--width", type=int, default=768, help="Image width (default: 768)")
    parser.add_argument("--height", type=int, default=1024, help="Image height (default: 1024)")
    parser.add_argument("--quantize", type=int, choices=[4, 8], default=8, help="Quantization bits (8 recommended for 48GB Mac)")
    parser.add_argument("--steps", type=int, default=None, help="Inference steps (auto per model if omitted)")
    parser.add_argument("--out", type=Path, default=None, help="Output PNG path")
    args = parser.parse_args()

    cli_name, model_arg, default_steps = ENGINES[args.model]
    bin_path = shutil.which(cli_name)
    if not bin_path:
        print(
            f"Error: '{cli_name}' not found in PATH. Run inside ai-studio:\n"
            "  cd ai-studio && uv run generate_image.py \"...\"",
            file=sys.stderr,
        )
        return 1

    final_prompt = PRESETS[args.preset].format(prompt=args.prompt)
    steps = args.steps if args.steps is not None else default_steps

    out_dir = Path("output/images")
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.out is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = out_dir / f"{args.preset}_{stamp}.png"
    else:
        out_path = args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [bin_path]
    if model_arg:
        cmd += ["--model", model_arg]
    cmd += [
        "--quantize",
        str(args.quantize),
        "--prompt",
        final_prompt,
        "--width",
        str(args.width),
        "--height",
        str(args.height),
        "--steps",
        str(steps),
        "--output",
        str(out_path),
    ]

    print(f"Generating ({args.model}, {args.quantize}-bit, {args.width}x{args.height}, {steps} steps)...")
    print(f"Prompt: {final_prompt}\n")
    subprocess.run(cmd, check=True)
    print(f"\nImage saved to: {out_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
