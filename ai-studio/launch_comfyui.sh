#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/tools/ComfyUI"
echo "Starting ComfyUI on Apple Silicon (MPS Metal) -> http://127.0.0.1:8188"
exec .venv/bin/python main.py --force-fp16 --listen 127.0.0.1 --port 8188
