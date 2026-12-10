
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import wave

from pathlib import Path
from datetime import datetime, timezone


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

STORY_FILE = ROOT / "artifacts" / "story_queue.json"
MODEL_DIR = ROOT / "models" / "mana_persian"

MODEL_FILE = MODEL_DIR / "fa_IR-mana-medium.onnx"
CONFIG_FILE = MODEL_DIR / "fa_IR-mana-medium.onnx.json"

OUTPUT_DIR = ROOT / "artifacts" / "audio"

# --------------------------------------------------
# MANA PERSIAN MALE VOICE
# --------------------------------------------------

MODEL_URL = (
    "https://huggingface.co/MahtaFetrat/"
    "Mana-Persian-Piper/resolve/main/"
    "fa_IR-mana-medium.onnx"
)

CONFIG_URL = (
    "https://huggingface.co/MahtaFetrat/"
    "Mana-Persian-Piper/resolve/main/"
    "fa_IR-mana-medium.onnx.json"
)

MODEL_SHA256 = (
    "e390c0e74ba71fd97c49ba662ee0c6e1724b462ba2d4561698af4f564840f126"
)

# --------------------------------------------------
# DOWNLOAD MODEL
# --------------------------------------------------

def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists() and destination.stat().st_size > 0:
        print(f"Already downloaded: {destination.name}")
        return

    temporary = destination.with_suffix(destination.suffix + ".part")

    print(f"Downloading: {destination.name}")

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MysteryToonAI/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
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

    print(f"Downloaded: {destination.name}")


def verify_model() -> None:
    print("Checking voice model integrity...")

    sha256 = hashlib.sha256()

    with MODEL_FILE.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    actual_hash = sha256.hexdigest()

    if actual_hash != MODEL_SHA256:
        MODEL_FILE.unlink(missing_ok=True)
        raise RuntimeError(
            "Voice model checksum does not match. "
            "The downloaded file was rejected."
        )

    print("Voice model verified successfully.")


def prepare_model() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    download_file(MODEL_URL, MODEL_FILE)
    download_file(CONFIG_URL, CONFIG_FILE)

    verify_model()


# --------------------------------------------------
# LOAD PIPER ENGINE
# --------------------------------------------------

def load_voice():
    try:
        from piper_tts import PiperVoice

    except ImportError as error:
        raise RuntimeError(
            "Piper is not installed. Run: pip install piper-tts"
        ) from error

    print("Loading Mana Persian male voice...")

    voice = PiperVoice.load(
        str(MODEL_FILE),
        config_path=str(CONFIG_FILE)
    )

    print("Voice engine is ready.")

    return voice


# --------------------------------------------------
# STORY TEXT
# --------------------------------------------------

def clean_text(text: str) -> str:
    text = str(text or "").strip()

    # Remove excessive blank lines.
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")

    return text


def build_story_text(item: dict) -> str:
    hook = clean_text(item.get("hook", ""))
    story = clean_text(item.get("story", ""))
    ending = clean_text(item.get("ending", ""))

    parts = [
        part for part in [hook, story, ending] if part
    ]

    return "\n\n".join(parts)


# --------------------------------------------------
# GENERATE AUDIO
# --------------------------------------------------

def safe_filename(value: str) -> str:
    result = "".join(
        char if char.isalnum() or char in "-_" else "_"
        for char in str(value)
    )

    return result[:80] or "mystery_story"


def generate_audio(
    voice,
    text: str,
    output_path: Path,
    length_scale: float
) -> None:

    from piper_tts import SynthesisConfig

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Slightly slower narration for suspense.
    synthesis_settings = SynthesisConfig(
        length_scale=length_scale,
        sentence_silence=0.35
    )

    print(f"Generating: {output_path.name}")

    with wave.open(str(output_path), "wb") as wav_file:
        voice.synthesize_wav(
            text,
            wav_file,
            syn_config=synthesis_settings
        )

    if not output_path.exists() or output_path.stat().st_size < 1000:
        output_path.unlink(missing_ok=True)
        raise RuntimeError("Audio generation failed or output is empty.")

    with wave.open(str(output_path), "rb") as wav_file:
        duration = wav_file.getnframes() / wav_file.getframerate()

    print(f"Audio created successfully: {output_path}")
    print(f"Duration: {duration:.1f} seconds")


# --------------------------------------------------
# LOAD STORIES
# --------------------------------------------------

def load_stories() -> list:
    if not STORY_FILE.exists():
        raise FileNotFoundError(
            f"Story file not found: {STORY_FILE}"
        )

    with STORY_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    items = data.get("items", [])

    if not isinstance(items, list):
        raise ValueError("The story_queue.json items field is invalid.")

    return items


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main() -> int:

    parser = argparse.ArgumentParser(
        description="MysteryToon AI Persian male voice generator"
    )

    selection = parser.add_mutually_exclusive_group(required=True)

    selection.add_argument(
        "--id",
        help="Generate audio for one story ID"
    )

    selection.add_argument(
        "--all",
        action="store_true",
        help="Generate audio for all stories"
    )

    selection.add_argument(
        "--text",
        help="Convert custom text into speech"
    )

    selection.add_argument(
        "--text-file",
        help="Read custom Persian text from a text file"
    )

    parser.add_argument(
        "--length-scale",
        type=float,
        default=1.08,
        help="Speech speed: higher means slower. Default: 1.08"
    )

    parser.add_argument(
        "--output-dir",
        default=str(OUTPUT_DIR),
        help="Audio output directory"
    )

    args = parser.parse_args()

    if not 0.7 <= args.length_scale <= 2.0:
        parser.error("--length-scale must be between 0.7 and 2.0")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Prepare model and voice.
        prepare_model()
        voice = load_voice()

        # Custom text mode.
        if args.text is not None or args.text_file:

            if args.text_file:
                text = Path(args.text_file).read_text(
                    encoding="utf-8"
                )
                filename = Path(args.text_file).stem
            else:
                text = args.text
                filename = "custom_story"

            text = clean_text(text)

            if not text:
                raise ValueError("No text was provided.")

            generate_audio(
                voice,
                text,
                output_dir / f"{safe_filename(filename)}.wav",
                args.length_scale
            )

            return 0

        # Story queue mode.
        stories = load_stories()

        if args.id:
            selected = [
                item for item in stories
                if str(item.get("id")) == str(args.id)
            ]

            if not selected:
                raise ValueError(
                    f"Story ID not found: {args.id}"
                )

        else:
            selected = stories

        if not selected:
            print("No stories found.")
            return 0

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

            if output_path.exists():
                print(f"Already exists, skipping: {output_path.name}")
                continue

            generate_audio(
                voice,
                text,
                output_path,
                args.length_scale
            )

            generated += 1

        print("--------------------------------")
        print(f"Audio files generated: {generated}")
        print(f"Output folder: {output_dir}")
        print("MysteryToon AI voice task completed.")

        return 0

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
