import json
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).parent; QUEUE=ROOT/'artifacts'/'story_queue.json'; SETTINGS=ROOT/'settings.json'
st.set_page_config(page_title='MysteryToon AI',page_icon='🕯️',layout='wide')
st.title('🕯️ MysteryToon AI')
st.caption('Persian horror stories · 3 connected episodes · 30 cinematic scene images · manual TikTok publishing')
def read(path,default):
 try:return json.loads(path.read_text(encoding='utf-8'))
 except Exception:return default
settings=read(SETTINGS,{}); items=read(QUEUE,{'items':[]}).get('items',[])
today=items[-1] if items else None
c1,c2,c3,c4=st.columns(4); c1.metric('Stories per day',settings.get('stories_per_day',1));c2.metric('Episodes per story',settings.get('parts_per_story',3));c3.metric('Images per episode',settings.get('images_per_part',10));c4.metric('Daily video target','3 MP4')
st.subheader('Production pipeline')
st.write('One connected Persian mystery story is divided into three continuous episodes. Each episode receives its own Ganji voice track, ten scene-specific images, right-to-left Persian subtitles and a vertical MP4.')
st.info('Voice style: calm, slower and subtly deeper. Voice pitch changes are not forced artificially; natural Ganji voice quality is prioritized.')
st.warning('Video generation runs in GitHub Actions. Generated MP4 files are available in the workflow Artifacts for seven days. TikTok publishing remains manual.')
st.subheader('Latest story')
if not today: st.info('No story package has been generated yet. Run the daily GitHub Actions workflow.')
else:
 st.markdown(f"**{today.get('title','Mystery story')}** · {today.get('date_utc','')}")
 for part in today.get('parts',[]):
  with st.expander(f"Part {part.get('part_number')}: {part.get('title')}"):
   st.write(part.get('hook',''));st.write(part.get('narration',''));st.caption(part.get('cliffhanger',''));st.caption(f"{len(part.get('image_prompts',[]))} scene prompts · target {part.get('target_duration_seconds',45)} seconds")
st.subheader('Free-tier safeguards')
st.write('- Cloudflare Workers AI credentials are read only from GitHub Secrets. Never paste tokens into chat or source files.')
st.write('- No paid fallback, automatic upgrade, or automatic TikTok publishing is configured.')
st.write('- If a free quota is exhausted or a stage fails, the workflow stops and reports the error.')
