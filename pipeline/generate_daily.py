from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import random
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "story_queue.json"

# One connected story per day, split into three continuous episodes.
STORIES = [
    {
        "title": "اتاق سیزده؛ مهمانی که هرگز نرفت",
        "character": "مرد جوانی به نام امین، با موهای مشکی کوتاه، پالتوی خاکستری و چهره‌ای خسته",
        "parts": [
            {"title": "کلید اتاق سیزده", "hook": "از زیرزمین خانه مادربزرگ، لیلا صدای مادر مرده‌اش را شنید.", "narration": "خانه سال‌ها خالی بود. نیمه‌شب صدای نفس عمیقی آمد. صبح، روی در خراش‌های تازه دید. همسایه هشدار داد: در را باز نکن؛ چیزی آن پایین صدای آدم‌ها را یاد می‌گیرد. لیلا باور نکرد. شب بعد چراغ‌قوه برداشت و پایین رفت. پشت در تاریک، مادرش دوباره او را صدا زد. لیلا دستگیره را چرخاند؛ همان لحظه صدای سه ضربه از پشت سرش بلند شد.", "cliffhanger": "اما در راهرو، هیچ‌کس نبود."},
            {"title": "صدایی پشت دیوار", "hook": "پشت در زیرزمین، اتاقی بود که در نقشه خانه وجود نداشت.", "narration": "لیلا در را باز کرد و از پله‌های باریک پایین رفت. اتاقی بدون پنجره روبه‌رویش بود؛ دیوارها پر از عکس‌های خودش بودند، از کودکی تا همین هفته. ناگهان ضبط‌صوتی روشن شد. صدای خود لیلا گفت: اگر صدایم را شنیدی، پشت سرت را نگاه نکن. چراغ‌قوه لرزید. سایه‌ای بلند روی دیوار افتاد. لیلا برگشت، اما کسی را ندید. بعد صدای قدم‌ها درست پشت گوشش پیچید.", "cliffhanger": "ضبط‌صوت این بار با صدای مادرش گفت: دیر رسیدی."},
            {"title": "مهمان قدیمی", "hook": "لیلا فهمید خانه آدم‌ها را نمی‌ترساند؛ آن‌ها را در خود نگه می‌دارد.", "narration": "او به طرف پله‌ها دوید، اما راه خروج ناپدید شده بود. دیوارها مثل سینه‌ای زنده بالا و پایین می‌رفتند. صدای مادربزرگ گفت: یکی باید جای من بماند. لیلا آینه کوچکش را روبه‌روی سایه گرفت؛ سایه در آینه دیده نمی‌شد. او آینه را شکست. نفس‌های خانه قطع شد و دری باریک باز شد. لیلا بیرون دوید و تا صبح به عقب نگاه نکرد.", "cliffhanger": "اما صبح، عکسی تازه از او در همان زیرزمین روی گوشی‌اش ظاهر شد."},
        ],
    },
    {
        "title": "خانه‌ای که نفس می‌کشید",
        "character": "دختری به نام لیلا با موهای تیره، ژاکت زرشکی و چراغ‌قوه کوچک",
        "parts": [
            {"title": "صدای زیرزمین", "hook": "در هتل مه‌آلود، پذیرشگر به امین هشدار داد: به صدای در زدن جواب نده.", "narration": "امین نیمه‌شب به هتل قدیمی رسید. باران به شیشه‌ها می‌کوبید. پذیرشگر کلیدی برنجی با شماره سیزده به او داد؛ اما چنین اتاقی در فهرست نبود. امین خندید و راه افتاد. آسانسور در طبقه‌ای تاریک ایستاد. چراغ‌های راهرو یکی‌یکی خاموش شدند. او کلید را در قفل چرخاند. اتاق خالی به نظر می‌رسید، تا این‌که سه ضربه از داخل کمد شنید.", "cliffhanger": "سپس صدایی از پشت در، نام امین را صدا زد."},
            {"title": "اتاق بدون پنجره", "hook": "امین تنها بود؛ اما تصویرش در آینه، حرکت‌های او را تقلید نمی‌کرد.", "narration": "او وارد اتاق شد و در را قفل کرد. تخت خاک‌گرفته و پرده‌های سنگین در تاریکی دیده می‌شدند. آینه ترک‌خورده بود. امین دستش را بالا برد، اما تصویرش بی‌حرکت ماند. ناگهان سایه‌ای پشت شیشه ظاهر شد. تلفنش روشن شد و پیامی آمد: از اتاق بیرون نرو. سه ضربه از دیوار شنیده شد. امین به طرف در رفت، اما دستگیره از آن سوی اتاق شروع به چرخیدن کرد.", "cliffhanger": "در آینه، کسی پشت سر او ایستاده بود."},
            {"title": "نفس آخر", "hook": "عکس قدیمی پذیرش ثابت می‌کرد امین بیست سال پیش هم در هتل بوده است.", "narration": "در باز شد و امین به لابی رسید. پذیرشگر عکسی نشانش داد؛ امین با همان پالتو کنار میز ایستاده بود. تاریخ عکس بیست سال قبل بود. مرد گفت: هر بار فراموش می‌کنی چرا برگشته‌ای. امین عقب رفت. چراغ‌ها خاموش شدند. وقتی روشن شدند، لابی خالی بود. کلید سیزده در دست امین می‌لرزید و صدای قدم‌هایی از طبقه بالا پایین می‌آمد.", "cliffhanger": "پشت عکس نوشته بود: مهمان بعدی همین حالا وارد شد."},
        ],
    },
    {
        "title": "تماس از فردای مرگ",
        "character": "مردی به نام نوید با موهای مشکی، پیراهن تیره و گوشی قدیمی",
        "parts": [
            {"title": "تماس ناشناس", "hook": "گوشی خاموش نوید زنگ خورد؛ تماس از شماره خودش بود، اما برای فردا.", "narration": "نوید گوشی قدیمی پدرش را در انباری پیدا کرد. سیم‌کارت نداشت و سال‌ها خاموش بود؛ با این حال نیمه‌شب روشن شد. تماس را جواب داد. صدای خودش گفت: فردا به ایستگاه نرو. نوید خندید و قطع کرد. چند ثانیه بعد تصویری رسید؛ خودش را در انتهای سکوی قطار نشان می‌داد. ساعت عکس، فردا بود. نوید تصویر را بزرگ کرد و مردی را پشت سر خودش دید.", "cliffhanger": "مرد صورت نداشت و مستقیم به دوربین نگاه می‌کرد."},
            {"title": "ایستگاه خالی", "hook": "نوید به ایستگاه نرفت؛ اما صدای قطار از داخل خانه بلند شد.", "narration": "تمام روز تلاش کرد تماس را فراموش کند. شب، سوت قطار از آشپزخانه آمد. چراغ‌ها خاموش شدند و گوشی دوباره زنگ خورد. صدای خودش گفت: تو نرفتی، پس او به خانه می‌آید. نوید در را قفل کرد. صدای چرخ‌های چمدان در راهرو پیچید. سه ضربه آرام به در خورد. از سوراخ در نگاه کرد؛ راهرو خالی بود، اما آینه انتهای آن مردی را نشان می‌داد.", "cliffhanger": "مرد در آینه لبخند زد؛ نوید اصلاً لبخند نمی‌زد."},
            {"title": "مسافر آخر", "hook": "نوید فهمید تماس از آینده نبود؛ از نسخه‌ای می‌آمد که جای او را می‌خواست.", "narration": "او گوشی را به آینه نزدیک کرد. صدا گفت: فقط یک نفر از این خانه بیرون می‌رود. تصویر داخل آینه دستش را روی شیشه گذاشت و سطح آن موج برداشت. شمارش معکوس روی گوشی آغاز شد. نوید با صندلی آینه را شکست. همه‌چیز ساکت شد. صبح، خانه خالی بود و فقط گوشی روی میز مانده بود. تماس تازه‌ای ثبت شده بود؛ با زمان فردا و نام یک نفر دیگر.", "cliffhanger": "آن نام، نام کسی بود که همین حالا این داستان را می‌خواند."},
        ],
    },
]

SCENE_TYPES = [
    "establishing wide shot showing the location and atmosphere",
    "medium shot of the main character entering or exploring the scene",
    "close-up of the character's worried expression",
    "important story object shown clearly in cinematic close-up",
    "over-the-shoulder view toward the mysterious location",
    "low-angle view emphasizing the unsettling environment",
    "subtle supernatural clue appearing in the background",
    "the character reacting to a strange sound or discovery",
    "dramatic reveal connected to the episode's cliffhanger",
    "final suspenseful cinematic frame that leads into the next episode",
]


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?؟۔])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def make_prompts(character: str, part: dict) -> list[str]:
    beats = split_sentences(part["narration"])
    prompts = []
    for i, scene_type in enumerate(SCENE_TYPES):
        beat = beats[min(i, len(beats) - 1)] if beats else part["title"]
        prompts.append(
            f"{scene_type}. Story beat: {beat}. Episode: {part['title']}. "
            f"Main character appearance must remain identical: {character}. "
            "Persian supernatural mystery atmosphere, coherent realistic 3D animated film still, "
            "vertical portrait composition, cinematic lighting, no text, no letters, no logo."
        )
    return prompts


def is_valid_today(item: dict, today: str) -> bool:
    if item.get("date_utc") != today or not isinstance(item.get("parts"), list):
        return False
    parts = item["parts"]
    return len(parts) == 3 and all(
        isinstance(p.get("id"), str)
        and isinstance(p.get("narration"), str) and p["narration"].strip()
        and isinstance(p.get("image_prompts"), list) and len(p["image_prompts"]) == 10
        for p in parts
    )


def refresh_story_text(item: dict) -> bool:
    """Update today's existing episode text without regenerating its 30 images."""
    seed = next((entry for entry in STORIES if entry["title"] == item.get("title")), None)
    if seed is None or not isinstance(item.get("parts"), list) or len(item["parts"]) != 3:
        return False
    changed = False
    for part, source in zip(item["parts"], seed["parts"]):
        part_changed = False
        for field in ("hook", "narration", "cliffhanger"):
            if part.get(field) != source[field]:
                part[field] = source[field]
                changed = True
                part_changed = True
        if part_changed and part.get("id"):
            old_audio = ROOT / "artifacts" / "audio" / f"{part['id']}.wav"
            old_audio.unlink(missing_ok=True)
    if changed:
        item["status"] = "ready-for-production"
    return changed


def main() -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}
        if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
            raise ValueError("artifacts/story_queue.json must contain an 'items' array.")
        today_items = [x for x in data["items"] if isinstance(x, dict) and x.get("date_utc") == today]
        valid = next((x for x in today_items if is_valid_today(x, today)), None)
        if valid:
            if refresh_story_text(valid):
                OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print(f"Updated narration for existing story {valid.get('id')}; old audio removed for regeneration. Existing images were preserved.")
            else:
                print(f"A complete 3-part story already exists for {today}: {valid.get('id')}; no duplicate generated.")
            return 0

        # Remove only today's incomplete/legacy records; preserve all previous dates.
        data["items"] = [x for x in data["items"] if not (isinstance(x, dict) and x.get("date_utc") == today)]
        seed = random.Random(today).choice(STORIES)
        story_id = hashlib.sha1(f"{today}-{seed['title']}-mysterytoon-v3".encode("utf-8")).hexdigest()[:10]
        item = {
            "id": story_id,
            "date_utc": today,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "title": seed["title"],
            "character": seed["character"],
            "language": "fa-AF",
            "status": "ready-for-production",
            "parts": [],
        }
        for number, part in enumerate(seed["parts"], 1):
            part_id = f"{story_id}-p{number}"
            item["parts"].append({
                "id": part_id,
                "part_number": number,
                "title": part["title"],
                "hook": part["hook"],
                "narration": part["narration"],
                "cliffhanger": part["cliffhanger"],
                "image_prompts": make_prompts(seed["character"], part),
                "target_duration_seconds": 45,
                "status": "ready-for-production",
            })
        data["items"].append(item)
        data["notice"] = "One connected Persian mystery story per UTC day; three continuous episodes; ten images per episode."
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Created one connected story with 3 parts and 30 scene prompts for {today}: {story_id}")
        return 0
    except Exception as exc:
        print(f"ERROR creating daily story: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
