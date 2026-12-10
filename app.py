import json
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).parent
QUEUE = ROOT / "artifacts" / "story_queue.json"
SETTINGS = ROOT / "settings.json"

st.set_page_config(page_title="MysteryToon AI", page_icon="🕯️", layout="wide")
st.title("🕯️ MysteryToon AI")
st.caption("Cloud control panel · Persian mystery stories · Free-first edition")

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

settings = load_json(SETTINGS, {"videos_per_day": 3, "language": "fa-AF", "mode": "free"})
queue = load_json(QUEUE, {"items": [], "notice": "No generated stories yet."})
items = queue.get("items", [])

c1, c2, c3 = st.columns(3)
c1.metric("Daily target", settings.get("videos_per_day", 3))
c2.metric("Stories in repository", len(items))
c3.metric("Mode", "Free only")

st.subheader("Automation status")
st.info("The cloud starter is connected to GitHub Actions for scheduled story-package generation. Video generation and TikTok publishing are not enabled until their separate free compute and official API steps are configured.")

st.subheader("Latest story packages")
if not items:
    st.warning("No story packages yet. The scheduled workflow will create them, or run pipeline/generate_daily.py locally.")
else:
    for item in reversed(items[-10:]):
        with st.expander(f"{item.get('title', 'Untitled')} · {item.get('created_at', '')}"):
            st.write(item.get("hook", ""))
            st.write(item.get("story", ""))
            st.caption("Status: " + item.get("status", "draft"))
            st.code(item.get("id", ""))

st.subheader("Free-tier safety")
st.write("- No payment method or paid API key is requested by this project.")
st.write("- No automatic upgrade is configured.")
st.write("- If a free quota is exhausted, the relevant job should stop rather than purchase credits.")
st.write("- Render's free filesystem is temporary; GitHub is used as the initial durable record.")
st.caption("This is the cloud control-panel foundation, not yet a finished AI animation or auto-publishing system.")
