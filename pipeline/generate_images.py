from __future__ import annotations
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STORY_FILE=ROOT/'artifacts/story_queue.json'; OUTPUT_DIR=ROOT/'artifacts/images'
MODEL_ID='@cf/black-forest-labs/flux-1-schnell'; API_BASE='https://api.cloudflare.com/client/v4/accounts'

def safe(v): return re.sub(r'[^a-zA-Z0-9_-]','_',str(v or 'scene'))[:90]
def credentials():
 t=os.getenv('CLOUDFLARE_API_TOKEN','').strip(); a=os.getenv('CLOUDFLARE_ACCOUNT_ID','').strip()
 if not t or not a: raise RuntimeError('Missing CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID GitHub Secrets.')
 return t,a
def generate(prompt,t,a):
 req=urllib.request.Request(f'{API_BASE}/{a}/ai/run/{MODEL_ID}',data=json.dumps({'prompt':prompt,'steps':4}).encode(),headers={'Authorization':f'Bearer {t}','Content-Type':'application/json','User-Agent':'MysteryToonAI/2.0'},method='POST')
 try:
  with urllib.request.urlopen(req,timeout=240) as r: result=json.loads(r.read().decode())
 except urllib.error.HTTPError as e: raise RuntimeError(f'Cloudflare HTTP {e.code}: {e.read().decode(errors="replace")[:800]}')
 if not result.get('success'): raise RuntimeError(f'Cloudflare error: {result.get("errors")}')
 raw=result.get('result',{}).get('image')
 if not raw: raise RuntimeError('Cloudflare returned no image data.')
 b=base64.b64decode(raw,validate=True)
 if not (b.startswith(b'\xff\xd8\xff') or b.startswith(b'\x89PNG\r\n\x1a\n')): raise RuntimeError('Image response is not JPEG/PNG.')
 return b
def main():
 p=argparse.ArgumentParser(); p.add_argument('--all',action='store_true'); p.add_argument('--id'); args=p.parse_args()
 try:
  data=json.loads(STORY_FILE.read_text(encoding='utf-8')); stories=data.get('items',[])
  from datetime import datetime, timezone
  today=datetime.now(timezone.utc).strftime('%Y-%m-%d')
  stories=[s for s in stories if s.get('date_utc')==today]
  if args.id: stories=[s for s in stories if s.get('id')==args.id]
  if not stories: raise RuntimeError('No matching story found.')
  token,account=credentials(); OUTPUT_DIR.mkdir(parents=True,exist_ok=True); made=skipped=0
  for story in stories:
   for part in story.get('parts',[]):
    pid=safe(part['id']); prompts=part.get('image_prompts',[])
    if len(prompts)!=10: raise RuntimeError(f'{pid}: expected exactly 10 scene prompts, got {len(prompts)}')
    for i,prompt in enumerate(prompts,1):
     path=OUTPUT_DIR/f'{pid}-scene{i:02d}.jpg'
     if path.exists() and path.stat().st_size>1000: skipped+=1; continue
     full=('Vertical 9:16 cinematic 3D animated horror mystery film still. Maintain the same character design, clothing, face and visual style throughout this episode. Depict this exact scene: '+prompt+'. Highly detailed, coherent composition, dramatic low-key lighting, atmospheric fog, expressive cinematic framing. No text, no letters, no subtitles, no logo, no watermark.')
     print(f'Generating {pid} scene {i}/10')
     raw=generate(full,token,account); tmp=path.with_suffix('.jpg.part'); tmp.write_bytes(raw); tmp.replace(path); made+=1; time.sleep(1.5)
  print(f'Images generated: {made}; already present: {skipped}')
 except Exception as e: print(f'ERROR: {e}',file=sys.stderr); return 1
 return 0
if __name__=='__main__': raise SystemExit(main())
