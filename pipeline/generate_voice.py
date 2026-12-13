from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
import wave
from array import array
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
STORY_FILE = ROOT / "artifacts" / "story_queue.json"
MODEL_DIR = ROOT / "models" / "ganji_persian"
MODEL_FILE = MODEL_DIR / "fa_IR-ganji-medium.onnx"
CONFIG_FILE = MODEL_DIR / "fa_IR-ganji-medium.onnx.json"
OUTPUT_DIR = ROOT / "artifacts" / "audio"
TIMING_FILE = OUTPUT_DIR / "subtitle_timings.json"
BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/fa/fa_IR/ganji/medium/"
SHA256 = "6a98504bb77dc2fd3a863c977d37e67a6a525fdf661917385d569a3ff78e6cae"
MD5 = "717462455e6abf8a4b8ea2365faaa41c"
TARGET_SECONDS = 90

def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 1_000:
        return
    request = urllib.request.Request(url, headers={"User-Agent": "MysteryToonAI/4.0"})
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
        if wav.getframerate() <= 0:
            raise RuntimeError(f"Invalid WAV sample rate: {path.name}")
        return wav.getnframes() / float(wav.getframerate())

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?؟۔])\s+", text.strip()) if s.strip()]

def synthesize_part(voice, part: dict, output: Path, length_scale: float) -> list[dict]:
    from piper_tts import SynthesisConfig
    text = " ".join(x.strip() for x in (part.get("hook", ""), part.get("narration", ""), part.get("cliffhanger", "")) if x.strip())
    sentences = split_sentences(text)
    if not sentences:
        raise RuntimeError(f"{part.get('id')}: no narration text.")
    output.parent.mkdir(parents=True, exist_ok=True)
    chunks = []
    timing = []
    cursor = 0.0
    params = None
    sample_rate = None
    silence_seconds = 0.16

    for index, sentence in enumerate(sentences, 1):
        chunk_path = output.with_name(f"{output.stem}-sentence-{index:02d}.wav")
        config = SynthesisConfig(length_scale=length_scale, sentence_silence=0.0, noise_scale=0.72)
        with wave.open(str(chunk_path), "wb") as wav_file:
            voice.synthesize_wav(sentence, wav_file, syn_config=config)
        with wave.open(str(chunk_path), "rb") as wav_file:
            current_params = wav_file.getparams()
            frames = wav_file.readframes(wav_file.getnframes())
        if params is None:
            params = current_params
            sample_rate = current_params.framerate
        elif (current_params.nchannels, current_params.sampwidth, current_params.framerate, current_params.comptype) != (
            params.nchannels, params.sampwidth, params.framerate, params.comptype
        ):
            raise RuntimeError("Piper returned inconsistent WAV formats between sentences.")
        duration = len(frames) / (params.framerate * params.nchannels * params.sampwidth)
        timing.append({"start": round(cursor, 4), "end": round(cursor + duration, 4), "text": sentence})
        chunks.append(frames)
        cursor += duration
        if index < len(sentences):
            silence_frames = int(sample_rate * silence_seconds)
            chunks.append(b"\x00" * silence_frames * params.nchannels * params.sampwidth)
            cursor += silence_seconds
        chunk_path.unlink(missing_ok=True)

    temp = output.with_suffix(".wav.part")
    with wave.open(str(temp), "wb") as final_wav:
        final_wav.setparams(params)
        for frames in chunks:
            final_wav.writeframesraw(frames)
    temp.replace(output)
    duration = wav_duration(output)
    if not 76.5 <= duration <= 103.5:
        output.unlink(missing_ok=True)
        raise RuntimeError(
            f"{output.name}: voice duration {duration:.1f}s is outside the safe 76.5-103.5s range. "
            "Adjust the script; do not cut or heavily speed up the narration."
        )
    print(f"Created {output.name}: {duration:.1f}s from {len(sentences)} timed sentences.")
    return timing

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate sentence-timed Persian Ganji narration for 90-second episodes.")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--length-scale", type=float, default=1.18)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not 0.85 <= args.length_scale <= 1.6:
        print("ERROR: --length-scale must be between 0.85 and 1.6.", file=sys.stderr)
        return 2
    try:
        data = json.loads(STORY_FILE.read_text(encoding="utf-8"))
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        stories = [s for s in data.get("items", []) if s.get("date_utc") == today and len(s.get("parts", [])) == 3]
        if not stories:
            raise RuntimeError("No complete three-part story found for today. Run generate_daily.py first.")
        download(BASE + "fa_IR-ganji-medium.onnx", MODEL_FILE)
        download(BASE + "fa_IR-ganji-medium.onnx.json", CONFIG_FILE)
        verify(MODEL_FILE, "sha256", SHA256)
        verify(CONFIG_FILE, "md5", MD5)
        from piper_tts import PiperVoice
        voice = PiperVoice.load(str(MODEL_FILE))
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        timings = {}
        for story in stories:
            for part in story["parts"]:
                output = OUTPUT_DIR / f"{part['id']}.wav"
                if output.exists() and not args.force and TIMING_FILE.exists():
                    old = json.loads(TIMING_FILE.read_text(encoding="utf-8"))
                    if part["id"] in old and 75 <= wav_duration(output) <= 110:
                        timings[part["id"]] = old[part["id"]]
                        print(f"Skip existing valid voice and timings: {output.name}")
                        continue
                timings[part["id"]] = synthesize_part(voice, part, output, args.length_scale)
        TIMING_FILE.write_text(json.dumps(timings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Ganji Persian voice files ready: {sum(len(s['parts']) for s in stories)}; sentence timing saved.")
        return 0
    except Exception as exc:
        print(f"ERROR generating voice: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
