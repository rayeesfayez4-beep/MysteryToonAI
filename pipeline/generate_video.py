
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import wave

from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

import arabic_reshaper
from bidi.algorithm import get_display


ROOT = Path(__file__).resolve().parents[1]

STORY_FILE = ROOT / "artifacts" / "story_queue.json"
IMAGE_DIR = ROOT / "artifacts" / "images"
AUDIO_DIR = ROOT / "artifacts" / "audio"
OUTPUT_DIR = ROOT / "artifacts" / "videos"

WIDTH = 1080
HEIGHT = 1920
FPS = 24

FONT_PATHS = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

# ------------------------------------------
# HELPERS
# ------------------------------------------

def safe_filename(value):
    value = str(value or "story")
    value = re.sub(r"[^a-zA-Z0-9_-]", "_", value)
    return value[:80] or "story"


def load_font(size):
    for path in FONT_PATHS:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)

    raise RuntimeError(
        "Arabic font not found. Install fonts-noto-core."
    )


def shape_persian(text):
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def load_stories():
    if not STORY_FILE.exists():
        raise FileNotFoundError(STORY_FILE)

    data = json.loads(STORY_FILE.read_text(encoding="utf-8"))

    items = data.get("items", [])

    if not isinstance(items, list):
        raise ValueError("Invalid story queue.")

    return items


def find_image(story_id):
    for extension in (".jpg", ".png", ".jpeg"):
        path = IMAGE_DIR / f"{story_id}{extension}"
        if path.exists():
            return path

    raise FileNotFoundError(
        f"No image found for story {story_id}"
    )


def get_audio_duration(audio_path):
    with wave.open(str(audio_path), "rb") as audio:
        return audio.getnframes() / audio.getframerate()


# ------------------------------------------
# SUBTITLES
# ------------------------------------------

def split_sentences(story):
    text = " ".join(
        str(story.get(field, "")).strip()
        for field in ("hook", "story", "ending")
        if story.get(field)
    )

    sentences = re.split(r"(?<=[.!?؟۔])\s+", text)

    return [s.strip() for s in sentences if s.strip()]


def wrap_text(text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        shaped = shape_persian(candidate)

        if font.getlength(shaped) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def subtitle_at_time(sentences, current_time, duration):
    if not sentences:
        return ""

    total_chars = sum(max(len(s), 1) for s in sentences)

    cursor = 0.0

    for sentence in sentences:
        part_duration = (
            duration * max(len(sentence), 1) / total_chars
        )

        if cursor <= current_time < cursor + part_duration:
            return sentence

        cursor += part_duration

    return sentences[-1]


def draw_subtitle(frame, text):
    if not text:
        return frame

    draw = ImageDraw.Draw(frame)
    font = load_font(62)

    lines = wrap_text(text, font, 900)
    lines = lines[:3]

    shaped_lines = [
        shape_persian(line)
        for line in lines
    ]

    line_heights = [
        draw.textbbox((0, 0), line, font=font)[3]
        - draw.textbbox((0, 0), line, font=font)[1]
        for line in shaped_lines
    ]

    line_gap = 15
    total_height = sum(line_heights) + line_gap * (len(lines) - 1)

    box_padding = 35
    box_height = total_height + box_padding * 2

    box_top = HEIGHT - 300 - box_height
    box_bottom = box_top + box_height

    draw.rounded_rectangle(
        (55, box_top, WIDTH - 55, box_bottom),
        radius=30,
        fill=(0, 0, 0, 190)
    )

    y = box_top + box_padding

    for line, line_height in zip(shaped_lines, line_heights):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]

        x = (WIDTH - text_width) // 2

        draw.text(
            (x, y),
            line,
            font=font,
            fill=(255, 255, 255),
            stroke_width=2,
            stroke_fill=(0, 0, 0)
        )

        y += line_height + line_gap

    return frame


# ------------------------------------------
# VIDEO FRAMES
# ------------------------------------------

def prepare_background(image_path):
    image = Image.open(image_path).convert("RGB")

    source_ratio = image.width / image.height
    target_ratio = WIDTH / HEIGHT

    if source_ratio > target_ratio:
        new_height = HEIGHT
        new_width = int(new_height * source_ratio)
    else:
        new_width = WIDTH
        new_height = int(new_width / source_ratio)

    image = image.resize(
        (new_width, new_height),
        Image.Resampling.LANCZOS
    )

    return image


def make_frame(background, frame_index, total_frames, subtitle):
    progress = frame_index / max(total_frames - 1, 1)

    zoom = 1.0 + 0.12 * progress

    scaled_width = int(background.width * zoom)
    scaled_height = int(background.height * zoom)

    image = background.resize(
        (scaled_width, scaled_height),
        Image.Resampling.LANCZOS
    )

    left = (scaled_width - WIDTH) // 2
    top = (scaled_height - HEIGHT) // 2

    image = image.crop(
        (left, top, left + WIDTH, top + HEIGHT)
    )

    image = image.convert("RGBA")

    if subtitle:
        image = draw_subtitle(image, subtitle)

    return image.convert("RGB")


# ------------------------------------------
# FFMPEG
# ------------------------------------------

def render_video(image_path, audio_path, story, output_path):

    duration = get_audio_duration(audio_path)

    if duration <= 0:
        raise RuntimeError("Audio duration is invalid.")

    sentences = split_sentences(story)

    if not sentences:
        raise RuntimeError("Story has no subtitle text.")

    total_frames = int(duration * FPS)

    background = prepare_background(image_path)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    silent_video = output_path.with_name(
        output_path.stem + "_silent.mp4"
    )

    command = [
        ffmpeg,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-r", str(FPS),
        "-i", "pipe:0",
        "-an",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(silent_video)
    ]

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE
    )

    try:
        for index in range(total_frames):
            current_time = index / FPS

            subtitle = subtitle_at_time(
                sentences,
                current_time,
                duration
            )

            frame = make_frame(
                background,
                index,
                total_frames,
                subtitle
            )

            process.stdin.write(frame.tobytes())

        process.stdin.close()

        error_output = process.stderr.read().decode(
            "utf-8", errors="replace"
        )

        return_code = process.wait()

        if return_code != 0:
            raise RuntimeError(
                f"Video encoding failed: {error_output[-2000:]}"
            )

        mux_command = [
            ffmpeg,
            "-y",
            "-i", str(silent_video),
            "-i", str(audio_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            "-metadata", "title=" + str(story.get("title", "MysteryToon")),
            str(output_path)
        ]

        result = subprocess.run(
            mux_command,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Audio mux failed: {result.stderr[-2000:]}"
            )

    finally:
        silent_video.unlink(missing_ok=True)

    if not output_path.exists() or output_path.stat().st_size < 10000:
        raise RuntimeError("Final MP4 is missing or invalid.")

    print(
        f"Created: {output_path.name} "
        f"({duration:.1f} seconds)"
    )


# ------------------------------------------
# MAIN
# ------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="MysteryToon AI video creator"
    )

    parser.add_argument(
        "--all",
        action="store_true"
    )

    parser.add_argument(
        "--id",
        help="Generate video for one story ID."
    )

    args = parser.parse_args()

    if not args.all and not args.id:
        args.all = True

    try:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        stories = load_stories()

        if args.id:
            stories = [
                item for item in stories
                if str(item.get("id")) == str(args.id)
            ]

            if not stories:
                raise ValueError("Story ID not found.")

        generated = 0
        skipped = 0

        for story in stories:

            story_id = safe_filename(
                story.get("id", "unknown")
            )

            output_path = OUTPUT_DIR / f"{story_id}.mp4"

            if output_path.exists():
                print(f"Already exists: {output_path.name}")
                skipped += 1
                continue

            image_path = find_image(story_id)
            audio_path = AUDIO_DIR / f"{story_id}.wav"

            if not audio_path.exists():
                raise FileNotFoundError(audio_path)

            print(f"Creating video for: {story.get('title', story_id)}")

            render_video(
                image_path,
                audio_path,
                story,
                output_path
            )

            generated += 1

        print("--------------------------------")
        print(f"Videos created: {generated}")
        print(f"Videos skipped: {skipped}")
        print(f"Output directory: {OUTPUT_DIR}")

        return 0

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
