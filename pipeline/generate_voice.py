
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import wave

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

STORY_FILE = ROOT / "artifacts" / "story_queue.json"

MODEL_DIR = ROOT / "models" / "ganji_persian"
MODEL_FILE = MODEL_DIR / "fa_IR-ganji-medium.onnx"
CONFIG_FILE = MODEL_DIR / "fa_IR-ganji-medium.onnx.json"

OUTPUT_DIR = ROOT / "artifacts" / "audio"

MODEL_URL = (
    "https://huggingface.co/rhasspy/piper-voices/"
    "resolve/main/fa/fa_IR/ganji/medium/"
    "fa_IR-ganji-medium.onnx"
)

CONFIG_URL = (
    "https://huggingface.co/rhasspy/piper-voices/"
    "resolve/main/fa/fa_IR/ganji/medium/"
    "fa_IR-ganji-medium.onnx.json"
)

MODEL_SHA256 = (
    "6a98504bb77dc2fd3a863c977d37e67a"
    "6a525fdf661917385d569a3ff78e6cae"
)

CONFIG_MD5 = "717462455e6abf8a4b8ea2365faaa41c"


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists() and destination.stat().st_size > 0:
        print(f"Already downloaded: {destination.name}")
        return

    temporary = destination.with_suffix(
        destination.suffix + ".part"
    )

    print(f"Downloading {destination.name}...")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MysteryToonAI/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            with temporary.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)

        temporary.replace(destination)

    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def verify_file(path: Path, algorithm: str, expected: str) -> None:
    digest = hashlib.new(algorithm)

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    actual = digest.hexdigest()

    if actual.lower() != expected.lower():
        path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Checksum verification failed: {path.name}"
        )

    print(f"Verified: {path.name}")


def prepare_model() -> None:
    download_file(MODEL_URL, MODEL_FILE)
    download_file(CONFIG_URL, CONFIG_FILE)

    verify_file(MODEL_FILE, "sha256", MODEL_SHA256)
    verify_file(CONFIG_FILE, "md5", CONFIG_MD5)


def load_voice():
    from piper_tts import PiperVoice

    print("Loading Ganji Persian male voice...")

    voice = PiperVoice.load(str(MODEL_FILE))

    print("Ganji voice is ready.")

    return voice


def clean_text(value) -> str:
    text = str(value or "").strip()

    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")

    return text


def safe_filename(value: str) -> str:
    result = "".join(
        char if char.isalnum() or char in "-_" else "_"
        for char in str(value)
    )

    return result[:80] or "mystery_story"


def build_story_text(item: dict) -> str:
    parts = []

    for field in ("hook", "story", "ending"):
        value = clean_text(item.get(field, ""))

        if value:
            parts.append(value)

    return "\n\n".join(parts)


def generate_audio(
    voice,
    text: str,
    output_path: Path,
    length_scale: float
) -> None:

    from piper_tts import SynthesisConfig

    output_path.parent.mkdir(parents=True, exist_ok=True)

    config = SynthesisConfig(
        length_scale=length_scale,
        sentence_silence=0.4
    )

    print(f"Generating audio: {output_path.name}")

    with wave.open(str(output_path), "wb") as wav_file:
        voice.synthesize_wav(
            text,
            wav_file,
            syn_config=config
        )

    if not output_path.exists() or output_path.stat().st_size < 1000:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Generated audio is empty or invalid.")

    with wave.open(str(output_path), "rb") as wav_file:
        duration = wav_file.getnframes() / wav_file.getframerate()

    print(f"Audio completed: {duration:.1f} seconds")


def load_stories() -> list:
    if not STORY_FILE.exists():
        raise FileNotFoundError(
            f"Story file not found: {STORY_FILE}"
        )

    with STORY_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Invalid story queue format.")

    items = data.get("items", [])

    if not isinstance(items, list):
        raise ValueError("Story queue items must be a list.")

    return items


def main() -> int:

    parser = argparse.ArgumentParser(
        description="MysteryToon AI - Ganji Persian Male Voice"
    )

    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument("--id", help="Generate one story by ID")
    group.add_argument("--all", action="store_true")
    group.add_argument("--text", help="Convert custom text")
    group.add_argument("--text-file", help="Convert a UTF-8 text file")

    parser.add_argument(
        "--length-scale",
        type=float,
        default=1.08
    )

    parser.add_argument(
        "--output-dir",
        default=str(OUTPUT_DIR)
    )

    args = parser.parse_args()

    if not 0.7 <= args.length_scale <= 2.0:
        parser.error("length-scale must be between 0.7 and 2.0")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        prepare_model()
        voice = load_voice()

        if args.text is not None or args.text_file:

            if args.text_file:
                source = Path(args.text_file)
                text = clean_text(
                    source.read_text(encoding="utf-8")
                )
                filename = source.stem
            else:
                text = clean_text(args.text)
                filename = "custom_story"

            if not text:
                raise ValueError("No text provided.")

            generate_audio(
                voice,
                text,
                output_dir / f"{safe_filename(filename)}.wav",
                args.length_scale
            )

            return 0

        stories = load_stories()

        if args.id:
            selected = [
                item for item in stories
                if str(item.get("id")) == str(args.id)
            ]

            if not selected:
                raise ValueError(f"Story ID not found: {args.id}")

        else:
            selected = stories

        generated = 0

        for item in selected:

            story_id = safe_filename(
                item.get("id", "unknown")
            )

            text = build_story_text(item)

            if not text:
                print(f"Skipping empty story: {story_id}")
                continue

            output_path = output_dir / f"{story_id}.wav"

            # Regenerate with the selected Ganji voice.
            if output_path.exists():
                output_path.unlink()

            generate_audio(
                voice,
                text,
                output_path,
                args.length_scale
            )

            generated += 1

        print("--------------------------------")
        print(f"Voice: Ganji Persian Male")
        print(f"Generated files: {generated}")
        print(f"Output: {output_dir}")

        return 0

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
