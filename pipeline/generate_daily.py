from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import random
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "story_queue.json"
TARGET_SECONDS = 90
IMAGES_PER_PART = 10

# Each episode is written as a continuous scene sequence. Keep the same
# character and location logic throughout the three connected parts.
STORIES = [
    {
        "title": "خانه‌ای که نفس می‌کشید",
        "character": "لیلا، دختر جوانی با موهای تیره تا شانه، ژاکت زرشکی، شلوار تیره و چراغ‌قوه کوچک نقره‌ای",
        "parts": [
            {
                "title": "صدای زیرزمین",
                "hook": "نیمه‌شب، لیلا از زیرزمین خانه مادربزرگ صدای نفس کشیدن شنید؛ در حالی که خانه خالی بود.",
                "narration": "لیلا پس از سال‌ها به خانه قدیمی مادربزرگش برگشت تا وسایل باقی‌مانده را جمع کند. خانه بوی چوب نم‌خورده می‌داد و تمام پنجره‌ها از داخل قفل بودند. هنگام مرتب کردن آشپزخانه، صدای سه ضربه از زیر کف‌پوش آمد. او فکر کرد لوله‌ها صدا می‌کنند، اما ضربه‌ها دقیقاً وقتی متوقف می‌شدند که لیلا حرکت می‌کرد. نیمه‌شب، صدای نفس عمیقی از پشت در زیرزمین بلند شد. لیلا چراغ‌قوه نقره‌ای‌اش را برداشت و پایین رفت. پله‌های چوبی زیر پایش ناله می‌کردند و هوای زیرزمین به شکل عجیبی گرم بود. روی در، خراش‌های تازه‌ای دیده می‌شد؛ انگار کسی از داخل تلاش کرده باشد بیرون بیاید. لیلا گوشش را به در چسباند و صدای مادربزرگش را شنید که نام او را آرام صدا می‌زد. اما مادربزرگش سه سال پیش مرده بود.",
                "cliffhanger": "در همان لحظه، صدای مادربزرگ از پشت سر لیلا گفت: «به آن در دست نزن.»",
            },
            {
                "title": "اتاق بدون پنجره",
                "hook": "لیلا از پله‌های زیرزمین پایین رفت؛ اما پشت در، اتاقی دید که در نقشه خانه وجود نداشت.",
                "narration": "صبح روز بعد، لیلا همسایه پیر را پیدا کرد و درباره صدای زیرزمین پرسید. پیرمرد رنگش پرید و گفت مادربزرگ همیشه در آن در را قفل می‌کرد؛ چون اتاق پشت آن، بخشی از خانه نبود. لیلا حرفش را باور نکرد و همان شب با چراغ‌قوه و کلید زنگ‌زده برگشت. قفل با صدای بلندی باز شد. پشت در، دوازده پله باریک به اتاقی بدون پنجره می‌رسید. دیوارهای اتاق پر از عکس‌های لیلا بود؛ از روز اول مکتب تا همین هفته. وسط اتاق یک ضبط‌صوت قدیمی روی میز قرار داشت. وقتی لیلا نزدیک شد، دستگاه خودبه‌خود روشن شد و صدای کودکی خودش را پخش کرد. بعد صدای مادربزرگ گفت: «اگر عکس تازه را دیدی، به تاریخ آن نگاه نکن.» لیلا به دیوار برگشت و عکسی دید که او را در همین اتاق نشان می‌داد؛ عکسی که هنوز گرفته نشده بود.",
                "cliffhanger": "در عکس، پشت سر لیلا زنی ایستاده بود که صورتش دقیقاً شبیه خود او بود.",
            },
            {
                "title": "مهمان همیشگی",
                "hook": "عکس تازه نشان می‌داد لیلا تنها کسی نیست که در خانه زندگی می‌کند.",
                "narration": "لیلا عکس را از دیوار کند و به طرف پله‌ها دوید، اما پله‌ها دیگر به آشپزخانه نمی‌رسیدند. راهرو پشت سرش کش آمده بود و دیوارها آرام بالا و پایین می‌رفتند؛ درست مثل سینه انسانی که نفس می‌کشد. چراغ‌قوه چند بار خاموش و روشن شد. از بلندگوی ضبط‌صوت، صدای مادربزرگ آمد: «من سال‌ها این خانه را بیدار نگه داشتم تا او بیرون نیاید.» لیلا پرسید آن زن داخل عکس کیست. صدای ضبط گفت: «نسخه‌ای از تو که اینجا ماند.» ناگهان زن شبیه لیلا در انتهای راهرو ظاهر شد و دستش را به سوی او دراز کرد. لیلا آینه کوچکی را از کیفش بیرون آورد. زن در آینه دیده نمی‌شد، اما سایه‌اش روی دیوار نزدیک‌تر می‌شد. لیلا آینه را روی زمین انداخت و آن را شکست. صدای نفس خانه قطع شد و دری باریک در دیوار باز شد.",
                "cliffhanger": "لیلا از خانه فرار کرد؛ اما روی گوشی‌اش عکسی تازه آمد: مادربزرگ پشت پنجره اتاق او ایستاده بود.",
            },
        ],
    },
    {
        "title": "اتاق سیزده؛ مهمانی که هرگز نرفت",
        "character": "امین، مرد جوانی با موهای مشکی کوتاه، پالتوی خاکستری، پیراهن تیره و چهره‌ای خسته",
        "parts": [
            {
                "title": "کلید اتاق سیزده",
                "hook": "پذیرشگر هتل کلید اتاق سیزده را به امین داد؛ با آن‌که در فهرست هتل چنین اتاقی نبود.",
                "narration": "امین در شبی بارانی به هتلی قدیمی رسید که در انتهای جاده کوهستانی قرار داشت. لابی خالی بود و ساعت دیواری روی دوازده و سیزده دقیقه ایستاده بود. پذیرشگر بدون آن‌که نامش را بپرسد، کلیدی برنجی با شماره سیزده روی میز گذاشت. امین گفت چنین اتاقی در فهرست نیست. پیرمرد فقط جواب داد: «امشب هست.» آسانسور او را به طبقه‌ای برد که چراغ‌هایش یکی‌یکی خاموش می‌شدند. راهرو بوی خاک و دود می‌داد. در انتهای راهرو، دری با شماره سیزده قرار داشت. وقتی امین قفل را باز کرد، اتاق کاملاً مرتب بود؛ یک تخت، یک میز و آینه‌ای بزرگ روبه‌روی پنجره. روی میز، عکس قدیمی مردی قرار داشت که دقیقاً شبیه امین بود. پشت عکس نوشته شده بود: «مهمان هنوز نرفته است.»",
                "cliffhanger": "سه ضربه از داخل کمد آمد و صدایی آرام گفت: «امین، این بار دیر کردی.»",
            },
            {
                "title": "آینه‌ای که دروغ می‌گفت",
                "hook": "امین دستش را بالا برد، اما تصویر داخل آینه حتی یک لحظه هم حرکت نکرد.",
                "narration": "امین در اتاق را قفل کرد و چند بار دستگیره را امتحان کرد. باران پشت پنجره شدیدتر شده بود، اما شیشه از بیرون خیس نبود؛ انگار پنجره رو به دیوار بسته‌ای باز می‌شد. او مقابل آینه ایستاد و دست راستش را بالا برد. تصویر داخل آینه بی‌حرکت ماند و فقط لبخند زد. امین عقب رفت و چراغ اتاق لرزید. تلفنش هیچ آنتنی نداشت، ولی پیامی روی صفحه ظاهر شد: «از آینه فاصله بگیر.» او به طرف در دوید. صدای چرخیدن کلید از بیرون آمد و در آرام باز شد. راهرو خالی بود، اما روی فرش رد پای خیس دیده می‌شد که از آینه اتاق شروع می‌شد و به سمت آسانسور می‌رفت. امین به آینه نگاه کرد؛ تصویرش حالا پشت سر او ایستاده بود و کلید شماره سیزده را در دست داشت.",
                "cliffhanger": "تصویر لب‌هایش را تکان داد و گفت: «تو باید جای من در اتاق بمانی.»",
            },
            {
                "title": "مهمان بعدی",
                "hook": "امین فهمید هتل مهمانانش را نگه نمی‌دارد؛ بلکه یکی از آن‌ها را جایگزین می‌کند.",
                "narration": "امین با صندلی به آینه ضربه زد، اما شیشه نشکست؛ سطح آن مثل آب موج برداشت. ناگهان صدای پذیرشگر از بلندگوی سقف شنیده شد: «لطفاً کلید را به مهمان بعدی بسپارید.» امین از اتاق بیرون پرید و به طرف لابی دوید. پشت میز، همان پذیرشگر پیر نشسته بود و دفتر بزرگی را ورق می‌زد. امین نام خودش را در صفحه‌ای دید که تاریخ آن بیست سال قبل بود. کنار نامش نوشته شده بود: «ورود انجام شد؛ خروج ثبت نشده.» او خواست دفتر را ببندد، اما دست‌هایش از سرما بی‌حس شده بود. پذیرشگر عکسی را نشانش داد؛ امین در همان لابی ایستاده بود، با همان پالتو و همان چهره، اما عکس متعلق به بیست سال پیش بود. دروازه هتل باز شد و نور صبح داخل آمد. امین به بیرون دوید و پشت سرش را نگاه نکرد.",
                "cliffhanger": "وقتی به جاده رسید، کلید سیزده در جیبش زنگ خورد و صدای پذیرشگر گفت: «مهمان بعدی رسید.»",
            },
        ],
    },
    {
        "title": "تماس از فردای مرگ",
        "character": "نوید، مرد جوانی با موهای مشکی، پیراهن تیره، شلوار ساده و گوشی قدیمی دکمه‌ای",
        "parts": [
            {
                "title": "شماره خودم",
                "hook": "گوشی خاموش نوید زنگ خورد؛ تماس از شماره خودش بود، اما تاریخ تماس فردا را نشان می‌داد.",
                "narration": "نوید هنگام پاک‌کاری انباری، گوشی قدیمی پدرش را داخل یک صندوق چوبی پیدا کرد. دستگاه سیم‌کارت نداشت و باتری آن سال‌ها پیش خراب شده بود. با این حال، نیمه‌شب صفحه گوشی روشن شد و زنگ خورد. روی نمایشگر نام خود نوید دیده می‌شد. او با تردید تماس را جواب داد. صدای خودش، خسته و بریده، گفت: «فردا به ایستگاه قطار نرو.» نوید خندید و تماس را قطع کرد. چند ثانیه بعد تصویری دریافت کرد؛ عکس خودش بود که در انتهای سکوی خالی ایستگاه ایستاده بود. ساعت عکس مربوط به فردا بود. نوید تصویر را بزرگ کرد و مردی را پشت سر خودش دید. مرد صورت نداشت و دستش را به سوی شانه نوید دراز کرده بود. نوید گوشی را خاموش کرد، اما صدای زنگ از داخل صندوق دوباره بلند شد.",
                "cliffhanger": "این بار پیام صوتی آمد: «اگر صدای قطار را در خانه شنیدی، دیگر دیر شده است.»",
            },
            {
                "title": "قطار در آشپزخانه",
                "hook": "نوید به ایستگاه نرفت؛ اما نیمه‌شب صدای قطار از داخل آشپزخانه بلند شد.",
                "narration": "تمام روز نوید تلاش کرد هشدار را فراموش کند. پرده‌ها را کشید و گوشی را داخل کشوی میز گذاشت. نزدیک نیمه‌شب، صدای سوت قطار از آشپزخانه آمد. لیوان‌ها روی میز لرزیدند و چراغ‌ها خاموش شدند. گوشی قدیمی دوباره زنگ خورد. همان صدای خودش گفت: «تو به ایستگاه نرفتی؛ حالا او به خانه می‌آید.» نوید در ورودی را قفل کرد و زنجیر را انداخت. صدای چرخ‌های چمدان در راهرو پیچید؛ آهسته و منظم، انگار کسی به خانه نزدیک می‌شد. سه ضربه آرام به در خورد. نوید از سوراخ در نگاه کرد. راهرو خالی بود، اما آینه انتهای راهرو مردی را نشان می‌داد که پشت در ایستاده بود. نوید برگشت؛ هیچ‌کس آنجا نبود. وقتی دوباره به آینه نگاه کرد، مرد این بار داخل خانه بود.",
                "cliffhanger": "مرد در آینه لبخند زد؛ اما نوید می‌دید که لب‌های خودش تکان نمی‌خورند.",
            },
            {
                "title": "مسافر آخر",
                "hook": "نوید فهمید تماس از آینده نبود؛ از نسخه‌ای می‌آمد که می‌خواست جای او را بگیرد.",
                "narration": "نوید گوشی را برداشت و آن را مقابل آینه گرفت. صدای داخل گوشی گفت: «فقط یک نفر از این خانه بیرون می‌رود.» تصویر آینه دستش را روی شیشه گذاشت و سطح آینه موج برداشت. روی نمایشگر شمارش معکوس آغاز شد. نوید صندلی چوبی را بلند کرد و به آینه کوبید. شیشه شکست و تمام چراغ‌های خانه خاموش شدند. برای چند ثانیه هیچ صدایی نبود. صبح، همسایه در خانه را باز کرد؛ اتاق‌ها خالی بودند و فقط گوشی قدیمی روی میز آشپزخانه مانده بود. صفحه آن روشن شد و تماس تازه‌ای ثبت کرد. شماره تماس‌گیرنده شماره نوید بود، اما نام مخاطب شخص دیگری بود. همسایه گوشی را برداشت و صدای مردی از آن پرسید: «نوید آنجاست؟» همسایه جواب نداد. از داخل گوشی صدای قطاری نزدیک شد.",
                "cliffhanger": "نام تماس بعدی، نام همان کسی بود که گوشی را در دست گرفته بود.",
            },
        ],
    },
]

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?؟۔])\s+", text.strip()) if s.strip()]

def make_prompts(character: str, part: dict) -> list[str]:
    sentences = split_sentences(part["narration"])
    if not sentences:
        raise ValueError(f"No narration sentences in {part['title']}")
    # 12 image prompts map to the story in order; if fewer sentences exist,
    # split long beats rather than filling with unrelated generic camera shots.
    beats = sentences[:]
    while len(beats) < IMAGES_PER_PART:
        index = max(range(len(beats)), key=lambda i: len(beats[i]))
        sentence = beats.pop(index)
        words = sentence.split()
        midpoint = max(1, len(words) // 2)
        beats[index:index] = [" ".join(words[:midpoint]), " ".join(words[midpoint:])]
    if len(beats) > IMAGES_PER_PART:
        # Merge adjacent short sentences without changing their order.
        while len(beats) > IMAGES_PER_PART:
            index = min(range(len(beats)-1), key=lambda i: len(beats[i]) + len(beats[i+1]))
            beats[index:index+2] = [beats[index] + " " + beats[index+1]]
    prompts = []
    for number, beat in enumerate(beats, 1):
        prompts.append(
            "Create one specific vertical 9:16 cinematic 3D animated film frame. "
            "Illustrate the following exact story moment literally and prominently; "
            "the named place, person, object, and action in this sentence must be visible. "
            "Do not substitute a generic haunted house, random hallway, unrelated person, "
            "or unrelated horror scene. If stairs are mentioned, show stairs; if a grandmother "
            "is mentioned, show the grandmother; if a basement is mentioned, show the basement. "
            f"Exact story moment ({number}/{IMAGES_PER_PART}): {beat}. "
            f"Episode location and continuity: {part['title']}. "
            f"Main character must remain visually identical in every image: {character}. "
            "Preserve the described action and setting. Atmospheric mystery lighting, "
            "coherent 3D animation, detailed scene composition, no text, no captions, "
            "no letters, no logos, no watermark, no graphic gore."
        )
    return prompts

def is_valid_today(item: dict, today: str) -> bool:
    if item.get("date_utc") != today or not isinstance(item.get("parts"), list):
        return False
    parts = item["parts"]
    return len(parts) == 3 and all(
        isinstance(p.get("id"), str)
        and isinstance(p.get("narration"), str) and len(p["narration"].split()) >= 90
        and isinstance(p.get("image_prompts"), list) and len(p["image_prompts"]) == IMAGES_PER_PART
        and int(p.get("target_duration_seconds", 0)) == TARGET_SECONDS
        for p in parts
    )

def refresh_story_text(item: dict) -> bool:
    seed = next((entry for entry in STORIES if entry["title"] == item.get("title")), None)
    if seed is None or len(item.get("parts", [])) != 3:
        return False
    changed = False
    for part, source in zip(item["parts"], seed["parts"]):
        old_prompts = part.get("image_prompts", [])
        for field in ("title", "hook", "narration", "cliffhanger"):
            if part.get(field) != source[field]:
                part[field] = source[field]
                changed = True
        prompts = make_prompts(seed["character"], source)
        if old_prompts != prompts:
            part["image_prompts"] = prompts
            changed = True
        if part.get("target_duration_seconds") != TARGET_SECONDS:
            part["target_duration_seconds"] = TARGET_SECONDS
            changed = True
        if changed and part.get("id"):
            for folder, suffix in (("audio", ".wav"), ("videos", ".mp4")):
                (ROOT / "artifacts" / folder / f"{part['id']}{suffix}").unlink(missing_ok=True)
    if changed:
        item["character"] = seed["character"]
        item["status"] = "ready-for-production"
    return changed

def main() -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}
        if not isinstance(data, dict) or not isinstance(data.get("items", []), list):
            raise ValueError("story_queue.json must contain an items array.")
        today_items = [x for x in data["items"] if isinstance(x, dict) and x.get("date_utc") == today]
        valid = next((x for x in today_items if is_valid_today(x, today)), None)
        if valid:
            if refresh_story_text(valid):
                OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print(f"Refreshed story {valid['id']} with 90-second scripts and scene-specific prompts.")
            else:
                print(f"A complete upgraded 3-part story already exists for {today}: {valid['id']}.")
            return 0

        # Replace only today's incomplete or old-format record; preserve history.
        data["items"] = [x for x in data["items"] if not (isinstance(x, dict) and x.get("date_utc") == today)]
        seed = random.Random(today).choice(STORIES)
        story_id = hashlib.sha1(f"{today}-{seed['title']}-mysterytoon-v4".encode("utf-8")).hexdigest()[:10]
        item = {
            "id": story_id, "date_utc": today,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "title": seed["title"], "character": seed["character"],
            "language": "fa-AF", "status": "ready-for-production", "parts": [],
        }
        for number, part in enumerate(seed["parts"], 1):
            item["parts"].append({
                "id": f"{story_id}-p{number}", "part_number": number,
                "title": part["title"], "hook": part["hook"],
                "narration": part["narration"], "cliffhanger": part["cliffhanger"],
                "image_prompts": make_prompts(seed["character"], part),
                "target_duration_seconds": TARGET_SECONDS, "status": "ready-for-production",
            })
        data["items"].append(item)
        data["notice"] = "One connected story per UTC day; three 90-second episodes; ten scene-matched images per episode."
        OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Created upgraded story: 3 episodes x 90 seconds, 30 scene-specific prompts. ID: {story_id}")
        return 0
    except Exception as exc:
        print(f"ERROR creating daily story: {exc}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
