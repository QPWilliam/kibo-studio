#!/usr/bin/env python3
"""
KIBO Studio — Paper Menu Photo -> Live 3-Language QR Menu Webpage (ES / EN / JP)
Uses local Vision AI (gemma3:27b in Ollama) on your Apple Silicon M5 Pro 48GB.

Usage:
  python3 menu_from_photo.py path/to/menu_photo.jpg --restaurant "Ramen Ichiban" --out output/ramen_ichiban_menu.html
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
import urllib.request
from pathlib import Path

OLLAMA_URL = "http://localhost:11434/api/chat"


def extract_menu_with_vision(image_path: Path, model: str) -> list[dict]:
    img_b64 = base64.b64encode(image_path.read_bytes()).decode("utf-8")

    system_prompt = (
        "You are an expert hospitality translator and menu digitizer fluent in Japanese, Spanish, and English. "
        "Analyze the menu photo carefully and extract every visible dish or drink item. "
        "Return ONLY a valid JSON array (no markdown fences, no commentary) where each element has:\n"
        '{"category": "Main|Side|Drink|Dessert", "price": "¥1,200", '
        '"name_es": "...", "desc_es": "...", '
        '"name_en": "...", "desc_en": "...", '
        '"name_ja": "...", "desc_ja": "...", '
        '"tags": ["Pork", "Spicy", "Vegan"]}'
    )

    payload = json.dumps(
        {
            "model": model,
            "stream": False,
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": "Extract all menu items from this photo and translate naturally into Spanish, English, and Japanese. Return ONLY the JSON array.",
                    "images": [img_b64],
                },
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    print(f"[1/2] Reading menu photo with local Vision AI ({model})...")
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        raw = data["message"]["content"].strip()

    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        if raw.endswith("```"):
            raw = raw.rsplit("```", 1)[0].strip()

    items = json.loads(raw)
    if not isinstance(items, list):
        raise ValueError("Model did not return a JSON list of menu items")
    print(f"      Extracted {len(items)} menu items!")
    return items


def build_menu_html(restaurant: str, items: list[dict]) -> str:
    safe_name = html.escape(restaurant)
    items_json = json.dumps(items, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{safe_name} — Digital QR Menu (ES / EN / JP)</title>
  <style>
    :root {{ --bg:#faf9f6; --card:#fff; --ink:#141413; --muted:#5c5b55; --border:#e5e2da; --accent:#c83e2b; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Plus Jakarta Sans",sans-serif; background:var(--bg); color:var(--ink); }}
    header {{ position:sticky; top:0; background:rgba(250,249,246,.94); backdrop-filter:blur(10px); border-bottom:1px solid var(--border); padding:1rem; display:flex; justify-content:space-between; align-items:center; gap:.75rem; }}
    h1 {{ margin:0; font-size:1.15rem; }}
    .langs {{ display:flex; gap:.3rem; background:#efece5; padding:3px; border-radius:999px; }}
    .langs button {{ border:0; background:transparent; padding:.4rem .7rem; border-radius:999px; font-weight:700; font-size:.78rem; cursor:pointer; color:var(--muted); }}
    .langs button.active {{ background:var(--ink); color:#fff; }}
    main {{ max-width:720px; margin:0 auto; padding:1.25rem 1rem 3rem; display:grid; gap:.85rem; }}
    .item {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:1rem; }}
    .top {{ display:flex; justify-content:space-between; gap:1rem; align-items:baseline; }}
    .top h2 {{ margin:0 0 .3rem; font-size:1rem; }}
    .price {{ font-weight:700; color:var(--accent); white-space:nowrap; }}
    p {{ margin:0 0 .5rem; font-size:.88rem; color:var(--muted); line-height:1.45; }}
    .tags {{ display:flex; flex-wrap:wrap; gap:.35rem; }}
    .tag {{ font-size:.72rem; font-weight:600; background:#f8ebe8; color:var(--accent); padding:.2rem .55rem; border-radius:999px; }}
    footer {{ text-align:center; padding:1rem; font-size:.78rem; color:var(--muted); }}
  </style>
</head>
<body>
  <header>
    <h1>{safe_name}</h1>
    <div class="langs">
      <button type="button" class="active" data-lang="es">ES</button>
      <button type="button" data-lang="en">EN</button>
      <button type="button" data-lang="ja">日本語</button>
    </div>
  </header>
  <main id="list"></main>
  <footer>Powered by KIBO Studio · Interactive 3-Language QR Menu</footer>
  <script>
    const ITEMS = {items_json};
    let lang = 'es';
    function render() {{
      document.getElementById('list').innerHTML = ITEMS.map(i => `
        <article class="item">
          <div class="top">
            <h2>${{i['name_' + lang] || i.name_en || i.name_ja || ''}}</h2>
            <span class="price">${{i.price || ''}}</span>
          </div>
          <p>${{i['desc_' + lang] || i.desc_en || i.desc_ja || ''}}</p>
          <div class="tags">${{(i.tags || []).map(t => `<span class="tag">${{t}}</span>`).join('')}}</div>
        </article>
      `).join('');
    }}
    document.querySelectorAll('.langs button').forEach(btn => {{
      btn.addEventListener('click', () => {{
        lang = btn.dataset.lang;
        document.querySelectorAll('.langs button').forEach(b => b.classList.toggle('active', b === btn));
        render();
      }});
    }});
    render();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a paper menu photo into a 3-language QR Menu webpage")
    parser.add_argument("image", type=Path, help="Path to menu photo (.jpg/.png)")
    parser.add_argument("--restaurant", required=True, help="Restaurant name")
    parser.add_argument("--model", default="gemma3:27b", help="Local Ollama vision model (default: gemma3:27b)")
    parser.add_argument("--out", type=Path, default=None, help="Output HTML file path")
    args = parser.parse_args()

    if not args.image.exists():
        print(f"Error: Image not found: {args.image}", file=sys.stderr)
        return 1

    items = extract_menu_with_vision(args.image, args.model)
    out_path = args.out or Path("output") / f"{args.image.stem}_qr_menu.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(build_menu_html(args.restaurant, items), encoding="utf-8")
    print(f"[2/2] Live 3-language QR menu generated: {out_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
