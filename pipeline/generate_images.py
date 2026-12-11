
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from pathlib import Path


# ==========================================
# MYSTERYTOON AI - IMAGE GENERATOR
# Cloudflare Workers AI - FLUX.1 schnell
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

STORY_FILE = ROOT / "artifacts" / "story_queue.json"
OUTPUT_DIR = ROOT / "artifacts" / "images"

MODEL_ID = "@cf/black-forest-labs/flux-1-schnell"

API_BASE = "https://api.cloudflare.com/client/v4/accounts"


# ==========================================
# SETTINGS
# ==========================================

def get_credentials():
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()

    if not token or not account_id:
        raise RuntimeError(
            "Missing CLOUDFLARE_API_TOKEN or "
            "CLOUDFLARE_ACCOUNT_ID GitHub Secrets."
        )

    return token, account_id


def safe_filename(value: str) -> str:
    value = str(value or "story")
    value = re.sub(r"[^a-zA-Z0-9_-]", "_", value)
    return value[:80] or "story"


# ==========================================
# LOAD STORIES
# ==========================================

def load_stories():
    if not STORY_FILE.exists():
        raise FileNotFoundError(
            f"Story file not found: {STORY_FILE}"
        )

    with STORY_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    items = data.get("items", [])

    if not isinstance(items, list):
        raise ValueError("Invalid story_queue.json format.")

    return items


# ==========================================
# BUILD IMAGE PROMPT
# ==========================================

def build_prompt(story: dict) -> str:

    title = str(story.get("title", "")).strip()
    hook = str(story.get("hook", "")).strip()
    description = str(story.get("story", "")).strip()

    return f"""
Create one cinematic illustration for a Persian mystery
and suspense animated short film.

Story title: {title}

Story opening: {hook}

Story description: {description}

VISUAL STYLE:
High-quality cinematic 3D animated movie illustration,
dark mysterious atmosphere, dramatic cinematic lighting,
realistic detailed environments, atmospheric fog,
deep shadows, expressive characters, professional
film composition, suspenseful storytelling.

IMPORTANT:
No text, no letters, no subtitles, no logos,
no watermarks, no typography.

Create a visually interesting scene that represents
the mystery of this story.
"""


# ==========================================
# CLOUDFLARE IMAGE GENERATION
# ==========================================

def generate_image(prompt: str, token: str, account_id: str):

    endpoint = (
        f"{API_BASE}/{account_id}/ai/run/{MODEL_ID}"
    )

    payload = {
        "prompt": prompt,
        "steps": 4
    }

    body = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "MysteryToonAI/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=240
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode(
            "utf-8", errors="replace"
        )

        raise RuntimeError(
            f"Cloudflare API error {error.code}: "
            f"{error_body[:1000]}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Network connection failed: {error}"
        ) from error

    if not result.get("success", False):
        raise RuntimeError(
            f"Cloudflare returned an error: "
            f"{result.get('errors', [])}"
        )

    image_data = result.get("result", {}).get("image")

    if not image_data:
        raise RuntimeError(
            "Cloudflare response did not contain an image."
        )

    try:
        return base64.b64decode(
            image_data,
            validate=True
        )
    except Exception as error:
        raise RuntimeError(
            "Could not decode generated image."
        ) from error


# ==========================================
# SAVE IMAGE
# ==========================================

def save_image(image_bytes: bytes, output_path: Path):

    if len(image_bytes) < 1000:
        raise RuntimeError(
            "Generated image is unexpectedly small."
        )

    # Check JPEG or PNG signature.
    is_jpeg = image_bytes.startswith(b"\xff\xd8\xff")
    is_png = image_bytes.startswith(b"\x89PNG\r\n\x1a\n")

    if not (is_jpeg or is_png):
        raise RuntimeError(
            "Generated file is not a valid JPEG or PNG image."
        )

    if is_png:
        output_path = output_path.with_suffix(".png")

    temporary = output_path.with_suffix(
        output_path.suffix + ".part"
    )

    try:
        temporary.write_bytes(image_bytes)
        temporary.replace(output_path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return output_path


# ==========================================
# MAIN
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="MysteryToon AI image generator"
    )

    parser.add_argument(
        "--id",
        help="Generate image for one story ID."
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Generate one image for each story."
    )

    args = parser.parse_args()

    # Default mode: one image per story.
    if not args.id and not args.all:
        args.all = True

    try:
        token, account_id = get_credentials()

        stories = load_stories()

        if args.id:
            stories = [
                item for item in stories
                if str(item.get("id")) == str(args.id)
            ]

            if not stories:
                raise ValueError(
                    f"Story ID not found: {args.id}"
                )

        if not stories:
            print("No stories found.")
            return 0

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        generated = 0
        skipped = 0

        for index, story in enumerate(stories, start=1):

            story_id = safe_filename(
                story.get("id", f"story_{index}")
            )

            output_path = OUTPUT_DIR / f"{story_id}.jpg"

            if output_path.exists():
                print(
                    f"Already exists, skipping: "
                    f"{output_path.name}"
                )
                skipped += 1
                continue

            prompt = build_prompt(story)

            print(
                f"[{index}/{len(stories)}] "
                f"Generating image for: "
                f"{story.get('title', story_id)}"
            )

            image_bytes = generate_image(
                prompt,
                token,
                account_id
            )

            saved_path = save_image(
                image_bytes,
                output_path
            )

            print(f"Image saved: {saved_path}")
            generated += 1

            # Small delay between requests.
            if index < len(stories):
                time.sleep(2)

        print("--------------------------------")
        print(f"Images generated: {generated}")
        print(f"Images skipped: {skipped}")
        print(f"Output folder: {OUTPUT_DIR}")
        print("MysteryToon AI image task completed.")

        return 0

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
