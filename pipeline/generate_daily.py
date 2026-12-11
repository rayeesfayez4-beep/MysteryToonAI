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
            {"title": "کلید اتاق سیزده", "hook": "در هتل مه‌آلود، پذیرشگر کلیدی به امین داد و فقط یک جمله گفت: اگر صدای در زدن را شنیدی، جواب نده.", "narration": "امین نیمه‌شب به هتل قدیمی رسید. باران به شیشه‌ها می‌کوبید و راهرو بوی نم می‌داد. پذیرشگر بدون آن‌که سرش را بلند کند، کلیدی برنجی به او داد. روی کلید عدد سیزده حک شده بود؛ اما در فهرست اتاق‌ها چنین شماره‌ای وجود نداشت. امین خندید و پرسید این شوخی چیست. مرد آرام گفت: این اتاق را به کسی نمی‌دهیم، مگر به کسی که خودش صدایش کند. امین چیزی نگفت و به طرف آسانسور رفت. وقتی در باز شد، چراغ راهرو یکی‌یکی خاموش شد. پشت سرش صدای سه ضربه آمد.", "cliffhanger": "و بعد، صدایی از داخل اتاق سیزده نام او را صدا زد."},
            {"title": "صدایی پشت دیوار", "hook": "امین مطمئن بود اتاق خالی است؛ اما صدای نفس کشیدن از پشت آینه می‌آمد.", "narration": "امین وارد اتاق شد. همه‌چیز قدیمی بود؛ تختی خاک‌گرفته، پرده‌ای سنگین و آینه‌ای ترک‌خورده. کلید را روی میز گذاشت و در را قفل کرد. چند دقیقه بعد، سه ضربه از داخل دیوار شنید. این بار صدا آرام‌تر بود؛ انگار کسی با ناخن روی چوب می‌کشید. امین به آینه نزدیک شد. تصویرش حرکت می‌کرد، اما یک لحظه دیرتر از خودش. او دستش را بالا برد؛ تصویر دستش را پایین نگه داشت. پشت آینه، سایه‌ای بلند ظاهر شد. تلفنش روشن شد و پیامی آمد: از اتاق بیرون نرو.", "cliffhanger": "در همان لحظه، دستگیره در از بیرون شروع به چرخیدن کرد."},
            {"title": "مهمان قدیمی", "hook": "وقتی در باز شد، امین خودش را در عکس قدیمی پذیرش دید؛ عکسی با تاریخ بیست سال قبل.", "narration": "امین به سمت در عقب رفت، اما قفل دیگر وجود نداشت. در آرام باز شد و راهرویی را نشان داد که به لابی هتل می‌رسید. پذیرشگر همان‌جا ایستاده بود و عکسی در دست داشت. در عکس، امین با همان پالتو کنار میز پذیرش ایستاده بود؛ اما عکس بیست سال پیش گرفته شده بود. مرد گفت: تو هر بار فراموش می‌کنی که چرا برگشته‌ای. امین فریاد زد که هرگز این‌جا نبوده است. ناگهان تمام چراغ‌ها خاموش شدند. وقتی روشن شدند، صندلی پذیرش خالی بود و کلید سیزده در دست امین می‌لرزید.", "cliffhanger": "روی پشت عکس نوشته شده بود: نوبت بعدی، مهمان تازه است."},
        ],
    },
    {
        "title": "خانه‌ای که نفس می‌کشید",
        "character": "دختری به نام لیلا با موهای تیره، ژاکت زرشکی و چراغ‌قوه کوچک",
        "parts": [
            {"title": "صدای زیرزمین", "hook": "هر شب خانه نفس می‌کشید؛ و لیلا تنها کسی بود که آن را می‌شنید.", "narration": "لیلا به خانه مادربزرگش برگشته بود؛ خانه‌ای که سال‌ها بسته مانده بود. شب اول، صدایی شبیه نفس عمیق از زیرزمین شنید. فکر کرد باد از پنجره می‌آید، اما پرده‌ها تکان نمی‌خوردند. صبح، روی در زیرزمین خط‌های تازه‌ای دید؛ انگار کسی از داخل با ناخن خراشیده باشد. همسایه پیر گفت آن در را هرگز باز نکن. لیلا پرسید چرا. پیرمرد فقط به پنجره طبقه بالا نگاه کرد و گفت: چون چیزی که آن پایین است، صدای تو را یاد گرفته.", "cliffhanger": "آن شب، از زیرزمین صدای مادر لیلا آمد؛ مادری که سال‌ها پیش مرده بود."},
            {"title": "اتاق بدون پنجره", "hook": "پشت در زیرزمین، پله‌ها به اتاقی می‌رسید که در نقشه خانه نبود.", "narration": "لیلا چراغ‌قوه را برداشت و قفل زنگ‌زده را باز کرد. پله‌ها به اتاقی کوچک می‌رسیدند؛ اتاقی بدون پنجره و با دیوارهایی پوشیده از عکس. در همه عکس‌ها، لیلا دیده می‌شد؛ از کودکی تا همین هفته. وسط اتاق، ضبط‌صوتی قدیمی روشن شد. صدای خودش از آن پخش می‌شد: اگر این را می‌شنوی، پشت سرت را نگاه نکن. لیلا خشک شد. نور چراغ‌قوه لرزید و روی دیوار، سایه‌ای بلندتر از قد انسان افتاد. او صدای قدم‌هایی را پشت سرش شنید، اما چیزی در اتاق نبود.", "cliffhanger": "صدای ضبط‌صوت دوباره گفت: من نگفتم چیزی را که پشت سرت است، نبینی."},
            {"title": "نفس آخر", "hook": "لیلا فهمید خانه صدای آدم‌ها را تقلید نمی‌کند؛ آن‌ها را نگه می‌دارد.", "narration": "لیلا به سمت پله‌ها دوید، اما راه خروج ناپدید شده بود. دیوارها آرام بالا و پایین می‌رفتند؛ درست مثل سینه‌ای که نفس می‌کشد. از میان عکس‌ها صدای مادربزرگش بلند شد و گفت: یکی باید جای من بماند. لیلا چراغ‌قوه را به زمین انداخت و آینه کوچک داخل کیفش را روبه‌روی دیوار گرفت. سایه در آینه دیده نمی‌شد. او آینه را شکست. صدای نفس خانه قطع شد و دری باریک باز شد. لیلا بیرون دوید و تا صبح به عقب نگاه نکرد.", "cliffhanger": "صبح، روی گوشی‌اش عکسی تازه ظاهر شد؛ لیلا داخل همان زیرزمین بود."},
        ],
    },
    {
        "title": "تماس از فردای مرگ",
        "character": "مردی به نام نوید با موهای مشکی، پیراهن تیره و گوشی قدیمی",
        "parts": [
            {"title": "تماس ناشناس", "hook": "گوشی نوید زنگ خورد؛ روی صفحه، نام خودش دیده می‌شد و تماس از فردا بود.", "narration": "نوید گوشی قدیمی پدرش را در انباری پیدا کرد. سیم‌کارت نداشت و باتری‌اش سال‌ها خراب بود. با این حال، نیمه‌شب روشن شد. صفحه فقط یک نام نشان می‌داد: نوید. تماس را جواب داد. صدای خودش از آن طرف گفت: هر اتفاقی افتاد، ساعت دو به ایستگاه نرو. نوید خندید و تماس را قطع کرد. چند ثانیه بعد، پیام دیگری رسید؛ تصویری از ایستگاه قطار، با خودش در انتهای سکو. ساعت عکس، فردا را نشان می‌داد.", "cliffhanger": "در تصویر، کسی پشت سر نوید ایستاده بود؛ کسی با صورت پوشیده."},
            {"title": "ایستگاه خالی", "hook": "نوید تصمیم گرفت به ایستگاه نرود؛ اما صدای قطار از داخل خانه بلند شد.", "narration": "تمام روز نوید تلاش کرد تماس را فراموش کند. شب، صدای سوت قطار از آشپزخانه آمد. پنجره‌ها لرزیدند و چراغ‌ها خاموش شدند. گوشی دوباره زنگ خورد. صدای خودش گفت: تو نرفتی، پس او به خانه می‌آید. نوید در را قفل کرد و پشت مبل پنهان شد. از راهرو صدای چرخیدن چرخ‌های چمدان شنیده شد. سایه‌ای از زیر در گذشت و ایستاد. سپس سه ضربه آرام به در خورد. نوید از سوراخ در نگاه کرد؛ راهرو خالی بود، اما آینه انتهای راهرو تصویر مردی را نشان می‌داد.", "cliffhanger": "مرد در آینه لبخند زد، در حالی که نوید لبخند نمی‌زد."},
            {"title": "مسافر آخر", "hook": "نوید فهمید تماس از آینده نبود؛ از نسخه‌ای می‌آمد که جای او را گرفته بود.", "narration": "نوید گوشی را به آینه نزدیک کرد. صدای آن طرف گفت: فقط یک نفر می‌تواند از این خانه بیرون برود. تصویر داخل آینه دستش را روی شیشه گذاشت و سطح آینه مثل آب موج برداشت. نوید عقب رفت و گوشی از دستش افتاد. صفحه روشن ماند و شمارش معکوس آغاز شد. او آینه را با صندلی شکست. همه‌چیز ساکت شد. صبح، پلیس خانه را خالی یافت؛ فقط گوشی روی میز بود. تماس تازه‌ای ثبت شده بود، با زمان فردا و نام یک نفر دیگر.", "cliffhanger": "آن نام، نام کسی بود که همین حالا این داستان را می‌خواند."},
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
