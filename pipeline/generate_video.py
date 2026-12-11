from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import wave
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
WIDTH, HEIGHT, FPS = 1080, 1920, 24
TARGET_SECONDS = 45.0
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    raise RuntimeError("Persian font not found. Ensure the workflow installs fonts-noto-core.")


# arabic-reshaper 3.x expects configuration when creating the reshaper,
# then exactly one text argument when calling reshape().
ARABIC_RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={"delete_harakat": False, "support_ligatures": True}
)

def rtl(text: str) -> str:
    return get_display(ARABIC_RESHAPER.reshape(text))


def audio_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as audio:
        if audio.getframerate() <= 0:
            raise RuntimeError(f"Invalid WAV sample rate: {path.name}")
        return audio.getnframes() / float(audio.getframerate())


def split_subtitles(part: dict) -> list[str]:
    text = " ".join(x.strip() for x in (part.get("hook", ""), part.get("narration", ""), part.get("cliffhanger", "")) if x.strip())
    sentences = [x.strip() for x in re.split(r"(?<=[.!?؟۔])\s+", text) if x.strip()]
    if not sentences and text:
        sentences = [text]
    return sentences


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
    # Keep captions to at most two lines. Rebalance overflow into two readable lines.
    if len(lines) > 2:
        all_text = " ".join(lines)
        words = all_text.split()
        first: list[str] = []
        second: list[str] = []
        for word in words:
            candidate = " ".join(first + [word])
            if not second and font.getlength(rtl(candidate)) <= max_width * 0.52:
                first.append(word)
            else:
                second.append(word)
        lines = [" ".join(first), " ".join(second)]
    return lines[:2]


def draw_subtitle(frame: Image.Image, text: str) -> Image.Image:
    if not text:
        return frame
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = load_font(56)
    lines = wrap_text(text, font, 920)
    shaped = [rtl(line) for line in lines]
    boxes = [draw.textbbox((0, 0), line, font=font, stroke_width=2) for line in shaped]
    heights = [box[3] - box[1] for box in boxes]
    line_gap, padding = 14, 26
    content_height = sum(heights) + line_gap * max(0, len(lines) - 1)
    box_height = content_height + padding * 2
    top = HEIGHT - 285 - box_height
    draw.rounded_rectangle(
        (42, top, WIDTH - 42, top + box_height),
        radius=26,
        fill=(0, 0, 0, 190),
        outline=(255, 255, 255, 55),
        width=2,
    )
    y = top + padding
    for line, box, line_height in zip(shaped, boxes, heights):
        text_width = box[2] - box[0]
        draw.text(
            ((WIDTH - text_width) // 2, y), line, font=font,
            fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255),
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


def render_part(part: dict, ffmpeg: str, force: bool = False) -> None:
    part_id = str(part["id"])
    target = OUTPUT_DIR / f"{part_id}.mp4"
    if target.exists() and target.stat().st_size > 20_000 and not force:
        print(f"Skip existing video: {target.name}")
        return

    images = []
    for index in range(1, 11):
        path = IMAGE_DIR / f"{part_id}-scene{index:02d}.jpg"
        if not path.exists():
            raise FileNotFoundError(f"Missing image {path.name}; generate images before rendering videos.")
        images.append(cover_image(path))

    audio_path = AUDIO_DIR / f"{part_id}.wav"
    if not audio_path.exists():
        raise FileNotFoundError(f"Missing audio {audio_path.name}; generate voice before rendering videos.")
    raw_duration = audio_duration(audio_path)
    speed_factor = raw_duration / TARGET_SECONDS
    if not 0.80 <= speed_factor <= 1.25:
        raise RuntimeError(
            f"{part_id}: voice is {raw_duration:.1f}s. It cannot be fitted naturally to 45s; "
            "revise the narration instead of using extreme speed."
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fitted_audio = OUTPUT_DIR / f"{part_id}-fitted.wav"
    subprocess.run(
        [ffmpeg, "-y", "-i", str(audio_path), "-filter:a", f"atempo={speed_factor:.6f}", "-ar", "24000", str(fitted_audio)],
        check=True, capture_output=True,
    )
    fitted_duration = audio_duration(fitted_audio)
    if not 40 <= fitted_duration <= 50:
        fitted_audio.unlink(missing_ok=True)
        raise RuntimeError(f"Fitted audio duration {fitted_duration:.1f}s is outside the 40-50 second target.")

    subtitles = split_subtitles(part)
    if not subtitles:
        fitted_audio.unlink(missing_ok=True)
        raise RuntimeError(f"No subtitle text found for {part_id}.")
    total_frames = round(fitted_duration * FPS)
    frames_per_scene = total_frames / 10.0
    weights = [max(1, len(sentence)) for sentence in subtitles]
    total_weight = sum(weights)
    spans = []
    cursor = 0.0
    for sentence, weight in zip(subtitles, weights):
        end = cursor + fitted_duration * weight / total_weight
        spans.append((cursor, end, sentence))
        cursor = end

    silent_video = OUTPUT_DIR / f"{part_id}-silent.mp4"
    command = [
        ffmpeg, "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "pipe:0", "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(silent_video),
    ]
    try:
        # Avoid a stderr pipe deadlock while many raw frames are being streamed.
        with open(OUTPUT_DIR / f"{part_id}-ffmpeg.log", "wb") as log_file:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log_file)
            try:
                assert process.stdin is not None
                for frame_index in range(total_frames):
                    time_now = frame_index / FPS
                    scene_index = min(9, int(time_now / fitted_duration * 10))
                    local = (time_now / fitted_duration * 10) - scene_index
                    base = images[scene_index].copy()
                    zoom = 1.0 + 0.035 * local
                    new_w, new_h = int(WIDTH * zoom), int(HEIGHT * zoom)
                    base = base.resize((new_w, new_h), Image.Resampling.LANCZOS)
                    base = base.crop(((new_w - WIDTH) // 2, (new_h - HEIGHT) // 2, (new_w + WIDTH) // 2, (new_h + HEIGHT) // 2))
                    if scene_index > 0 and local < 0.10:
                        base = Image.blend(images[scene_index - 1], base, max(0.0, min(1.0, local / 0.10)))
                    caption = next((s for start, end, s in spans if start <= time_now < end), subtitles[-1])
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
            raise RuntimeError(f"FFmpeg video encoding failed: {log_text}")
        subprocess.run(
            [ffmpeg, "-y", "-i", str(silent_video), "-i", str(fitted_audio),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
             "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(target)],
            check=True, capture_output=True,
        )
        print(f"Created {target.name}: {fitted_duration:.1f}s, 10 images, Persian RTL subtitles.")
    finally:
        silent_video.unlink(missing_ok=True)
        fitted_audio.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render vertical MysteryToon episodes with Persian subtitles.")
    parser.add_argument("--all", action="store_true", help="Render all parts of today's complete story.")
    parser.add_argument("--force", action="store_true", help="Rebuild videos even if MP4 files already exist.")
    args = parser.parse_args()
    try:
        if not STORY_FILE.exists():
            raise FileNotFoundError("artifacts/story_queue.json was not found.")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        data = json.loads(STORY_FILE.read_text(encoding="utf-8"))
        stories = [s for s in data.get("items", []) if s.get("date_utc") == today and len(s.get("parts", [])) == 3]
        if not stories:
            raise RuntimeError("No complete three-part story found for today. Run generate_daily.py first.")
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        for story in stories:
            for part in story["parts"]:
                render_part(part, ffmpeg, force=args.force)
        return 0
    except Exception as exc:
        print(f"ERROR rendering video: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
