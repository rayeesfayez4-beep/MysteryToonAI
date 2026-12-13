from __future__ import annotations

import argparse
import glob
import json
import subprocess
import sys
import wave
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path

import arabic_reshaper
import imageio_ffmpeg
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STORY_FILE = ROOT / "artifacts" / "story_queue.json"
IMAGE_DIR = ROOT / "artifacts" / "images"
AUDIO_DIR = ROOT / "artifacts" / "audio"
OUTPUT_DIR = ROOT / "artifacts" / "videos"
TIMING_FILE = AUDIO_DIR / "subtitle_timings.json"
WIDTH, HEIGHT, FPS = 1080, 1920, 24
TARGET_SECONDS = 90.0
IMAGES_PER_PART = 10
RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={"delete_harakat": False, "support_ligatures": True}
)

def rtl(text: str) -> str:
    return get_display(RESHAPER.reshape(text), base_dir='R')

@lru_cache(maxsize=8)
def load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = []
    for pattern in (
        "/usr/share/fonts/**/*Vazirmatn*Regular*.ttf",
        "/usr/share/fonts/**/*Vazirmatn*.ttf",
        "/usr/share/fonts/**/*NotoSansArabic*Regular*.ttf",
        "/usr/share/fonts/**/*NotoNaskhArabic*Regular*.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        candidates.extend(glob.glob(pattern, recursive=True))
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    raise RuntimeError("No supported Persian font found. Install fonts-vazirmatn or fonts-noto-core.")

def audio_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as audio:
        if audio.getframerate() <= 0:
            raise RuntimeError(f"Invalid WAV sample rate: {path.name}")
        return audio.getnframes() / float(audio.getframerate())

def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = (current + " " + word).strip()
        if font.getlength(rtl(candidate)) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [text]

def draw_subtitle(frame: Image.Image, text: str) -> Image.Image:
    if not text.strip():
        return frame
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = 48
    font = load_font(font_size)
    lines = wrap_text(text, font, 930)
    while len(lines) > 4 and font_size > 36:
        font_size -= 2
        font = load_font(font_size)
        lines = wrap_text(text, font, 930)
    shaped = [rtl(line) for line in lines]
    boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=1) for line in shaped]
    heights = [max(1, box[3] - box[1]) for box in boxes]
    line_gap, padding = 12, 24
    content_height = sum(heights) + line_gap * max(0, len(lines) - 1)
    box_height = content_height + padding * 2
    top = HEIGHT - 250 - box_height
    draw.rounded_rectangle(
        (38, top, WIDTH - 38, top + box_height),
        radius=24, fill=(0, 0, 0, 205), outline=(255, 255, 255, 75), width=2,
    )
    y = top + padding
    for line, box, line_height in zip(shaped, boxes, heights):
        text_width = box[2] - box[0]
        draw.text(
            ((WIDTH - text_width) // 2, y - box[1]), line, font=font,
            fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255),
        )
        y += line_height + line_gap
    return Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")

def cover_image(path: Path) -> Image.Image:
    with Image.open(path) as source:
        image = source.convert("RGB")
    scale = max(WIDTH / image.width, HEIGHT / image.height)
    new_width, new_height = int(image.width * scale), int(image.height * scale)
    image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    left, top = (new_width - WIDTH) // 2, (new_height - HEIGHT) // 2
    return image.crop((left, top, left + WIDTH, top + HEIGHT))

def render_part(part: dict, ffmpeg: str, timings: dict, force: bool = False) -> None:
    part_id = str(part["id"])
    target = OUTPUT_DIR / f"{part_id}.mp4"
    if target.exists() and target.stat().st_size > 20_000 and not force:
        print(f"Skip existing video: {target.name}")
        return

    images = []
    for index in range(1, IMAGES_PER_PART + 1):
        path = IMAGE_DIR / f"{part_id}-scene{index:02d}.jpg"
        if not path.exists():
            raise FileNotFoundError(f"Missing scene-matched image {path.name}; generate images first.")
        images.append(cover_image(path))

    audio_path = AUDIO_DIR / f"{part_id}.wav"
    if not audio_path.exists():
        raise FileNotFoundError(f"Missing audio {audio_path.name}; generate voice first.")
    raw_duration = audio_duration(audio_path)
    speed_factor = raw_duration / TARGET_SECONDS
    if not 0.85 <= speed_factor <= 1.15:
        raise RuntimeError(
            f"{part_id}: Ganji audio is {raw_duration:.1f}s; cannot fit naturally to 90s "
            f"(allowed raw range 76.5-103.5s). Rewrite the script; audio will not be cut."
        )

    if part_id not in timings or not timings[part_id]:
        raise RuntimeError(f"{part_id}: sentence timing data is missing; regenerate voice with the upgraded voice script.")
    scaled_spans = []
    for item in timings[part_id]:
        start = float(item["start"]) / speed_factor
        end = float(item["end"]) / speed_factor
        scaled_spans.append((start, end, str(item["text"])))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fitted_audio = OUTPUT_DIR / f"{part_id}-fitted.wav"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(audio_path), "-filter:a", f"atempo={speed_factor:.6f}",
         "-ar", "24000", str(fitted_audio)],
        check=True, capture_output=True,
    )
    fitted_duration = audio_duration(fitted_audio)
    if abs(fitted_duration - TARGET_SECONDS) > 0.6:
        fitted_audio.unlink(missing_ok=True)
        raise RuntimeError(f"{part_id}: fitted audio is {fitted_duration:.2f}s, not 90s; refusing to truncate.")

    total_frames = round(TARGET_SECONDS * FPS)
    silent_video = OUTPUT_DIR / f"{part_id}-silent.mp4"
    command = [
        ffmpeg, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "pipe:0", "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(silent_video),
    ]
    try:
        with open(OUTPUT_DIR / f"{part_id}-ffmpeg.log", "wb") as log_file:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_file)
            try:
                assert process.stdin is not None
                for frame_index in range(total_frames):
                    time_now = frame_index / FPS
                    scene_index = min(IMAGES_PER_PART - 1, int(time_now / TARGET_SECONDS * IMAGES_PER_PART))
                    local = (time_now / TARGET_SECONDS * IMAGES_PER_PART) - scene_index
                    base = images[scene_index].copy()
                    zoom = 1.0 + 0.025 * local
                    new_w, new_h = int(WIDTH * zoom), int(HEIGHT * zoom)
                    base = base.resize((new_w, new_h), Image.Resampling.LANCZOS)
                    base = base.crop(((new_w - WIDTH) // 2, (new_h - HEIGHT) // 2,
                                      (new_w + WIDTH) // 2, (new_h + HEIGHT) // 2))
                    if scene_index > 0 and local < 0.08:
                        base = Image.blend(images[scene_index - 1], base, max(0.0, min(1.0, local / 0.08)))
                    caption = next((text for start, end, text in scaled_spans if start <= time_now < end), "")
                    if not caption and scaled_spans:
                        caption = scaled_spans[-1][2] if time_now >= scaled_spans[-1][0] else scaled_spans[0][2]
                    frame = draw_subtitle(base, caption)
                    process.stdin.write(frame.tobytes())
                process.stdin.close()
                return_code = process.wait()
            except Exception:
                if process.poll() is None:
                    process.kill()
                process.wait()
                raise
        if return_code != 0:
            log_text = (OUTPUT_DIR / f"{part_id}-ffmpeg.log").read_text(encoding="utf-8", errors="replace")[-1500:]
            raise RuntimeError(f"FFmpeg encoding failed: {log_text}")
        subprocess.run(
            [ffmpeg, "-y", "-i", str(silent_video), "-i", str(fitted_audio),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
             "-b:a", "160k", "-af", "apad", "-t", str(TARGET_SECONDS),
             "-movflags", "+faststart", str(target)],
            check=True, capture_output=True,
        )
        print(f"Created {target.name}: 90.0s, 1080x1920, {IMAGES_PER_PART} story-matched images, timed Persian RTL subtitles.")
    finally:
        silent_video.unlink(missing_ok=True)
        fitted_audio.unlink(missing_ok=True)

def main() -> int:
    parser = argparse.ArgumentParser(description="Render exact 90-second vertical MysteryToon episodes with timed Persian subtitles.")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        if not STORY_FILE.exists() or not TIMING_FILE.exists():
            raise FileNotFoundError("Story or subtitle timing file is missing. Run generate_daily.py and generate_voice.py first.")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = json.loads(STORY_FILE.read_text(encoding="utf-8"))
        timings = json.loads(TIMING_FILE.read_text(encoding="utf-8"))
        stories = [s for s in data.get("items", []) if s.get("date_utc") == today and len(s.get("parts", [])) == 3]
        if not stories:
            raise RuntimeError("No complete three-part story found for today. Run generate_daily.py first.")
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        for story in stories:
            for part in story["parts"]:
                if int(part.get("target_duration_seconds", 0)) != int(TARGET_SECONDS):
                    raise RuntimeError(f"{part.get('id')}: story target is not 90 seconds.")
                render_part(part, ffmpeg, timings, force=args.force)
        return 0
    except Exception as exc:
        print(f"ERROR rendering video: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
