import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).parent
QUEUE = ROOT / "artifacts" / "story_queue.json"
SETTINGS = ROOT / "settings.json"

st.set_page_config(page_title="MysteryToon AI", page_icon="🕯️", layout="wide")
st.title("🕯️ MysteryToon AI")
st.caption("Persian mystery stories · 3 connected 90-second episodes · 30 scene-matched images · manual TikTok publishing")

def read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

settings = read(SETTINGS, {})
items = read(QUEUE, {"items": []}).get("items", [])
today = items[-1] if items else None

c1, c2, c3, c4 = st.columns(4)
c1.metric("Stories per day", settings.get("stories_per_day", 1))
c2.metric("Episodes per story", settings.get("parts_per_story", 3))
c3.metric("Images per episode", settings.get("images_per_part", 12))
c4.metric("Duration per episode", f"{settings.get('target_part_seconds', 90)} sec")

st.subheader("Production pipeline")
st.write(
    "One connected Persian mystery story is split into three continuous episodes. "
    "Each episode targets exactly 90 seconds, with a separate Ganji narration, "
    "ten scene-specific images, and sentence-timed Persian RTL subtitles."
)
st.info(
    "Voice: calm, slow and mysterious. Subtitle rendering uses Vazirmatn when available, "
    "Arabic shaping and right-to-left layout. The renderer refuses to cut narration "
    "or force extreme speed changes."
)
st.warning(
    "Image generation uses the Cloudflare free allocation. If its daily quota is exhausted, "
    "the workflow stops; this project has no paid fallback or automatic billing. "
    "TikTok publishing remains manual."
)
st.subheader("Latest story")
if not today:
    st.info("No story package has been generated yet. Run the daily GitHub Actions workflow.")
else:
    st.markdown(f"**{today.get('title', 'Mystery story')}** · {today.get('date_utc', '')}")
    for part in today.get("parts", []):
        with st.expander(f"Part {part.get('part_number')}: {part.get('title')}"):
            st.write(part.get("hook", ""))
            st.write(part.get("narration", ""))
            st.caption(part.get("cliffhanger", ""))
            st.caption(
                f"{len(part.get('image_prompts', []))} scene prompts · "
                f"target {part.get('target_duration_seconds', 90)} seconds"
            )
st.subheader("Free-tier safeguards")
st.write(
    "- Cloudflare credentials are read only from GitHub Secrets. Never paste tokens into chat or source files.\n"
    "- No paid fallback, automatic upgrade, payment method, or automatic TikTok publishing is configured.\n"
    "- If a free quota is exhausted or a production stage fails, the workflow stops and reports the error."
)
