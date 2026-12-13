from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STORY_FILE = ROOT / "artifacts" / "story_queue.json"
OUTPUT_DIR = ROOT / "artifacts" / "images"
MODEL_ID = "@cf/black-forest-labs/flux-1-schnell"
API_BASE = "https://api.cloudflare.com/client/v4/accounts"


def safe(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(value or "scene"))[:90]


def credentials() -> tuple[str, str]:
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    if not token or not account:
        raise RuntimeError("Missing CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID in GitHub Actions Secrets.")
    return token, account


def response_to_image(response_bytes: bytes, content_type: str) -> bytes:
    """Accept Cloudflare's binary image response or JSON/base64 image response."""
    raw = response_bytes
    if "json" in content_type.lower() or raw.lstrip().startswith(b"{"):
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Cloudflare returned malformed JSON instead of an image.") from exc
        if payload.get("success") is False:
            raise RuntimeError(f"Cloudflare API error: {payload.get('errors', [])}")
        image_value = (payload.get("result") or {}).get("image")
        if not image_value:
            raise RuntimeError(f"Cloudflare JSON response has no result.image field: {str(payload)[:500]}")
        try:
            raw = base64.b64decode(image_value, validate=True)
        except Exception as exc:
            raise RuntimeError("Cloudflare result.image was not valid base64 data.") from exc
    try:
        with Image.open(io.BytesIO(raw)) as image:
            image.load()
            converted = image.convert("RGB")
            output = io.BytesIO()
            converted.save(output, format="JPEG", quality=94, optimize=True)
            return output.getvalue()
    except Exception as exc:
        raise RuntimeError(f"Cloudflare response could not be decoded as an image (content-type: {content_type or 'unknown'}).") from exc


def generate(prompt: str, token: str, account: str) -> bytes:
    url = f"{API_BASE}/{account}/ai/run/{MODEL_ID}"
    payload = json.dumps({"prompt": prompt, "steps": 4}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "image/jpeg, application/json",
            "User-Agent": "MysteryToonAI/3.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            raw = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        raise RuntimeError(f"Cloudflare HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Cloudflare: {exc.reason}") from exc
    return response_to_image(raw, content_type)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate ten scene-matched images per episode using Cloudflare FLUX.")
    parser.add_argument("--all", action="store_true", help="Process all parts in today's story.")
    parser.add_argument("--id", help="Process only the story with this ID.")
    parser.add_argument("--limit", type=int, default=30, help="Maximum new images in this run (default: 30).")
    parser.add_argument("--force", action="store_true", help="Regenerate images even if files already exist.")
    args = parser.parse_args()
    if args.limit < 1:
        print("ERROR: --limit must be at least 1.", file=sys.stderr)
        return 2
    try:
        if not STORY_FILE.exists():
            raise FileNotFoundError("artifacts/story_queue.json was not found.")
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = json.loads(STORY_FILE.read_text(encoding="utf-8"))
        stories = [s for s in data.get("items", []) if s.get("date_utc") == today]
        if args.id:
            stories = [s for s in stories if s.get("id") == args.id]
        stories = [s for s in stories if len(s.get("parts", [])) == 3]
        if not stories:
            raise RuntimeError("No complete three-part story matched today. Run generate_daily.py first.")

        jobs = []
        for story in stories:
            for part in story["parts"]:
                prompts = part.get("image_prompts", [])
                if len(prompts) != 10:
                    raise RuntimeError(f"{part.get('id', 'unknown')}: expected 10 prompts, found {len(prompts)}.")
                pid = safe(part["id"])
                for index, prompt in enumerate(prompts, 1):
                    target = OUTPUT_DIR / f"{pid}-scene{index:02d}.jpg"
                    if target.exists() and target.stat().st_size > 1_000 and not args.force:
                        try:
                            with Image.open(target) as image:
                                image.verify()
                            continue
                        except Exception:
                            target.unlink(missing_ok=True)
                    jobs.append((pid, index, prompt, target))
        if not jobs:
            print("All 30 scene images already exist and are readable; nothing to generate.")
            return 0
        if len(jobs) > args.limit:
            print(f"Image safety limit: {args.limit} new images this run; {len(jobs) - args.limit} will remain for a later run.")
            jobs = jobs[:args.limit]

        token, account = credentials()
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        made = 0
        for pid, index, prompt, target in jobs:
            full_prompt = (
                "Vertical 9:16 cinematic 3D animated Persian supernatural mystery film still. "
                "Keep the same main character identity, face, hairstyle and clothing across all scenes. "
                f"Depict this exact scene faithfully: {prompt}. "
                "High-quality coherent composition, detailed environment and cinematic lighting appropriate to this exact location. Do not add unmentioned places or objects. "
                "No text, no letters, no subtitles, no logo, no watermark, no graphic gore."
            )
            print(f"Generating {pid} scene {index}/10 ({made + 1}/{len(jobs)} new images)")
            image_bytes = generate(full_prompt, token, account)
            temp = target.with_suffix(".jpg.part")
            temp.write_bytes(image_bytes)
            temp.replace(target)
            made += 1
            # A small pause helps avoid sending requests too rapidly; no paid fallback is used.
            if made < len(jobs):
                time.sleep(1.0)
        print(f"Images generated: {made}; pending jobs: {max(0, 30 - made)}")
        return 0
    except Exception as exc:
        print(f"ERROR generating images: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
