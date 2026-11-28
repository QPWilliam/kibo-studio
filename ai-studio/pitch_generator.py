#!/usr/bin/env python3
"""
KIBO Studio — Local Multilingual Outreach & Proposal Generator
Uses your local Ollama model (qwen3.6:latest) to write high-converting outreach messages
in Spanish, English, and polite Japanese (Keigo) using the 'free live sample' method.

Usage:
  python3 pitch_generator.py --business "Ramen Ichiban" --type "restaurante de ramen en Shibuya" --channel "Instagram DM" --demo-url "https://kibo-studio.vercel.app/#demo-menu"
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request

OLLAMA_URL = "http://localhost:11434/api/chat"


def generate_pitches(business: str, biz_type: str, channel: str, demo_url: str, model: str) -> str:
    system_prompt = (
        "You are a senior freelance sales strategist for KIBO Studio, a boutique digital studio "
        "offering multilingual websites (ES/EN/JP), interactive QR menus, and AI-powered video/photo localization. "
        "You write short, warm, non-pushy, high-converting outreach messages using the 'I built a free preview for you' method. "
        "Never sound spammy. Keep each message concise enough for mobile reading."
    )
    user_prompt = f"""
Create 3 ready-to-send outreach messages for this prospect:
- Business name: {business}
- Business type / detail: {biz_type}
- Contact channel: {channel}
- Live preview link: {demo_url}

Deliver in Markdown with 3 clearly separated sections:
1. **Español** (cercano, profesional, directo)
2. **English** (crisp, polite, modern)
3. **日本語 (Keigo / 丁寧語)** (respetuoso y natural para dueños de negocios en Japón)

Each message should:
- Mention a genuine compliment or observation about their business.
- Share the preview link with zero obligation.
- Offer to customize and launch it in 48 hours if they like it.
"""
    payload = json.dumps(
        {
            "model": model,
            "stream": False,
            "options": {"temperature": 0.6},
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
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["message"]["content"].strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate ES/EN/JP client outreach messages locally with Ollama")
    parser.add_argument("--business", required=True, help="Prospect business name")
    parser.add_argument("--type", required=True, dest="biz_type", help="Business type and context")
    parser.add_argument("--channel", default="Instagram DM / WhatsApp / LINE", help="Outreach channel")
    parser.add_argument("--demo-url", default="https://kibo-studio.vercel.app/#demo-menu", help="URL to your sample/demo")
    parser.add_argument("--model", default="qwen3.6:latest", help="Local Ollama model")
    args = parser.parse_args()

    try:
        output = generate_pitches(args.business, args.biz_type, args.channel, args.demo_url, args.model)
    except Exception as exc:
        print(f"Error calling local Ollama ({OLLAMA_URL}): {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
