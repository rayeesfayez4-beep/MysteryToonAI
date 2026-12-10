from pathlib import Path
from datetime import datetime, timezone
import json, random, hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "story_queue.json"
SETTINGS = ROOT / "settings.json"

SEEDS = [
    {
        "title": "چراغی در خانه متروکه",
        "hook": "هر شب، در خانه‌ای که بیست سال خالی بود، چراغ طبقه دوم روشن می‌شد...",
        "story": "در پایان یک کوچه قدیمی، خانه‌ای متروکه قرار داشت. مردم می‌گفتند هیچ‌کس در آن زندگی نمی‌کند. اما هر شب، درست نیمه‌شب، چراغ اتاق طبقه دوم روشن می‌شد. سارا تصمیم گرفت راز آن را کشف کند. وقتی وارد خانه شد، روی میز عکسی دید که تصویر خودش در آن بود؛ عکسی که همان روز گرفته شده بود. ناگهان صدایی از پشت سرش گفت: «بالاخره برگشتی.»",
        "ending": "پشت سر سارا چه کسی ایستاده بود؟"
    },
    {
        "title": "تماس از شماره خاموش",
        "hook": "گوشی خاموششده‌ی مرد، هر شب رأس ساعت سه زنگ می‌خورد...",
        "story": "امیر تلفن قدیمی پدرش را در کشوی میز پیدا کرد. گوشی سال‌ها خاموش بود و سیم‌کارت نداشت. اما همان شب، رأس ساعت سه، زنگ خورد. امیر با ترس پاسخ داد. صدای پدرش را شنید که گفت: «به زیرزمین نرو.» تماس قطع شد. چند دقیقه بعد، از زیرزمین صدای سه ضربه آمد. امیر به در نگاه کرد؛ دستگیره آرام‌آرام پایین می‌رفت.",
        "ending": "چه کسی پشت در زیرزمین بود؟"
    },
    {
        "title": "اتاقی که در نقشه نبود",
        "hook": "در هتل، اتاق شماره ۱۲ هیچ‌وقت در نقشه وجود نداشت...",
        "story": "مسافری خسته وارد هتلی قدیمی شد. کارمند پذیرش کلید اتاق ۱۲ را به او داد، اما در نقشه راهرو فقط اتاق‌های ۱۰ و ۱۱ و ۱۳ دیده می‌شد. نیمه‌شب، صدای قدم‌هایی از پشت دیوار آمد. مسافر کلید را چرخاند و دری باریک ظاهر شد. پشت آن اتاقی بود با همان چمدان، همان لباس و تصویری از خودش که روی تخت خوابیده بود.",
        "ending": "آیا او قبلاً در آن اتاق بوده بود؟"
    },
    {
        "title": "پیامی از فردا",
        "hook": "پیامک فقط چهار کلمه داشت: فردا از خانه بیرون نرو...",
        "story": "نادر هرگز به شماره ناشناس پاسخ نمی‌داد، اما پیام این بار عجیب بود: «فردا از خانه بیرون نرو.» فرستنده شماره خودش بود. صبح روز بعد، پیام دیگری رسید: «به پنجره نگاه نکن.» نادر پرده را کنار زد و خودش را در آن سوی خیابان دید؛ همان لباس، همان چهره، اما با لبخندی که هرگز ندیده بود.",
        "ending": "کدام‌یک از آن دو نادر واقعی بود؟"
    },
    {
        "title": "صدای قدم‌ها در طبقه بالا",
        "hook": "آن‌ها در خانه‌ای یک‌طبقه زندگی می‌کردند؛ پس صدای قدم‌ها از کجا می‌آمد؟",
        "story": "خانواده‌ای به خانه‌ای کوچک نقل مکان کرد. هر شب صدای قدم‌ها از سقف شنیده می‌شد. پدر گفت شاید شاخه‌های درخت باشد. اما یک شب، صدای کشیده‌شدن صندلی آمد. صبح، روی سقف اتاق کودک رد پاهایی از گرد و خاک دیده می‌شد؛ رد پاهایی که از داخل سقف شروع می‌شد و کنار تخت پایان می‌یافت.",
        "ending": "چه چیزی بالای سقف پنهان شده بود؟"
    },
]

def main():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {"videos_per_day": 3}
    count = max(1, min(int(settings.get("videos_per_day", 3)), 3))
    existing = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    already = [x for x in existing.get("items", []) if x.get("date_utc") == today]
    if already:
        print(f"Already generated {len(already)} package(s) for {today}; skipping duplicate run.")
        return

    pool = SEEDS.copy()
    random.Random(today).shuffle(pool)
    created = []
    for idx, seed in enumerate(pool[:count], start=1):
        raw_id = f"{today}-{idx}-{seed['title']}"
        story_id = hashlib.sha1(raw_id.encode("utf-8")).hexdigest()[:10]
        created.append({
            "id": story_id,
            "date_utc": today,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "title": seed["title"],
            "hook": seed["hook"],
            "story": seed["story"],
            "ending": seed["ending"],
            "language": settings.get("language", "fa-AF"),
            "status": "story-package-draft",
            "note": "Template-based MVP. Connect an approved local/free model before calling this AI-generated."
        })

    existing.setdefault("items", []).extend(created)
    existing["notice"] = "Story packages generated. Animation, voice, subtitles, and publishing are separate next-stage integrations."
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created {len(created)} story package(s) for {today}.")

if __name__ == "__main__":
    main()
