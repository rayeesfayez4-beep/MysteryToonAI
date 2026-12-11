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
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/fa/fa_IR/ganji/medium/"
SHA256 = "6a98504bb77dc2fd3a863c977d37e67a6a525fdf661917385d569a3ff78e6cae"
MD5 = "717462455e6abf8a4b8ea2365faaa41c"


def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 1_000:
        return
    request = urllib.request.Request(url, headers={"User-Agent": "MysteryToonAI/3.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        temp = path.with_suffix(path.suffix + ".part")
        temp.write_bytes(response.read())
        temp.replace(path)


def verify(path: Path, algorithm: str, expected: str) -> None:
    digest = hashlib.new(algorithm, path.read_bytes()).hexdigest().lower()
    if digest != expected:
        path.unlink(missing_ok=True)
        raise RuntimeError(f"Checksum verification failed for {path.name}.")


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def valid_wav(path: Path) -> bool:
    try:
        return path.exists() and path.stat().st_size > 10_000 and 20 <= wav_duration(path) <= 90
    except (wave.Error, EOFError, OSError, ZeroDivisionError):
        return False


def synthesize(voice, text: str, output: Path, length_scale: float) -> float:
    from piper_tts import SynthesisConfig

    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".wav.part")
    config = SynthesisConfig(
        length_scale=length_scale,
        sentence_silence=0.55,
        noise_scale=0.72,
        noise_w=0.85,
    )
    with wave.open(str(temp), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file, syn_config=config)
    try:
        duration = wav_duration(temp)
        if not 25 <= duration <= 70:
            raise RuntimeError(
                f"Narration duration is {duration:.1f}s; expected 25-70s before final fitting. "
                "Please adjust the narration text rather than forcing extreme speed."
            )
        temp.replace(output)
        print(f"Created {output.name}: {duration:.1f}s")
        return duration
    finally:
        temp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Persian Ganji voice audio for each story part.")
    parser.add_argument("--all", action="store_true", help="Process every part in today's complete story.")
    parser.add_argument("--length-scale", type=float, default=1.18)
    parser.add_argument("--force", action="store_true", help="Regenerate audio even if a valid WAV already exists.")
    args = parser.parse_args()
    if not 0.85 <= args.length_scale <= 1.6:
        print("ERROR: --length-scale must be between 0.85 and 1.6.", file=sys.stderr)
        return 2
    try:
        if not STORY_FILE.exists():
            raise FileNotFoundError(f"Story queue not found: {STORY_FILE}")
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = json.loads(STORY_FILE.read_text(encoding="utf-8"))
        stories = [s for s in data.get("items", []) if s.get("date_utc") == today and len(s.get("parts", [])) == 3]
        if not stories:
            raise RuntimeError("No complete three-part story found for today. Run generate_daily.py first.")
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        needed = []
        for story in stories:
            for part in story["parts"]:
                if not part.get("id") or not part.get("narration"):
                    raise RuntimeError("A story part is missing its ID or narration text.")
                output = OUTPUT_DIR / f"{part['id']}.wav"
                if not args.force and valid_wav(output):
                    print(f"Skip existing valid audio: {output.name}")
                    continue
                needed.append((part, output))
        if not needed:
            print("All three valid voice files already exist; nothing to generate.")
            return 0

        download(BASE + "fa_IR-ganji-medium.onnx", MODEL_FILE)
        download(BASE + "fa_IR-ganji-medium.onnx.json", CONFIG_FILE)
        verify(MODEL_FILE, "sha256", SHA256)
        verify(CONFIG_FILE, "md5", MD5)
        from piper_tts import PiperVoice
        voice = PiperVoice.load(str(MODEL_FILE))
        for part, output in needed:
            text = " ".join(x.strip() for x in (part.get("hook", ""), part.get("narration", ""), part.get("cliffhanger", "")) if x.strip())
            synthesize(voice, text, output, args.length_scale)
        print(f"Ganji Persian voice files ready: {len(stories) * 3}")
        return 0
    except Exception as exc:
        print(f"ERROR generating voice: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
