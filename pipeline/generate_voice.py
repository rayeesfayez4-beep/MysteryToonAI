from __future__ import annotations
import argparse, hashlib, json, urllib.request, wave, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; STORY_FILE=ROOT/'artifacts/story_queue.json'
MODEL_DIR=ROOT/'models/ganji_persian'; MODEL_FILE=MODEL_DIR/'fa_IR-ganji-medium.onnx'; CONFIG_FILE=MODEL_DIR/'fa_IR-ganji-medium.onnx.json'; OUTPUT_DIR=ROOT/'artifacts/audio'
BASE='https://huggingface.co/rhasspy/piper-voices/resolve/main/fa/fa_IR/ganji/medium/'
SHA='6a98504bb77dc2fd3a863c977d37e67a6a525fdf661917385d569a3ff78e6cae'; MD5='717462455e6abf8a4b8ea2365faaa41c'
def download(url,path):
 path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists() and path.stat().st_size>1000:return
 req=urllib.request.Request(url,headers={'User-Agent':'MysteryToonAI/2.0'})
 with urllib.request.urlopen(req,timeout=180) as r: path.write_bytes(r.read())
def verify(path,alg,expected):
 h=hashlib.new(alg); h.update(path.read_bytes())
 if h.hexdigest().lower()!=expected: path.unlink(missing_ok=True); raise RuntimeError(f'Checksum failed: {path.name}')
def synthesize(voice,text,path,scale):
 from piper_tts import SynthesisConfig
 path.parent.mkdir(parents=True,exist_ok=True)
 cfg=SynthesisConfig(length_scale=scale,sentence_silence=0.65,noise_scale=0.72,noise_w=0.85)
 with wave.open(str(path),'wb') as wav: voice.synthesize_wav(text,wav,syn_config=cfg)
 with wave.open(str(path),'rb') as wav: dur=wav.getnframes()/wav.getframerate()
 print(f'{path.name}: {dur:.1f}s raw narration')
 if dur<25 or dur>65: raise RuntimeError(f'{path.name} narration is {dur:.1f}s; outside safe 25-65s range. Adjust narration before rendering.')
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--all',action='store_true'); ap.add_argument('--length-scale',type=float,default=1.18); args=ap.parse_args()
 try:
  download(BASE+'fa_IR-ganji-medium.onnx',MODEL_FILE); download(BASE+'fa_IR-ganji-medium.onnx.json',CONFIG_FILE); verify(MODEL_FILE,'sha256',SHA); verify(CONFIG_FILE,'md5',MD5)
  from piper_tts import PiperVoice
  voice=PiperVoice.load(str(MODEL_FILE)); data=json.loads(STORY_FILE.read_text(encoding='utf-8'))
  from datetime import datetime, timezone
  today=datetime.now(timezone.utc).strftime('%Y-%m-%d')
  stories=[x for x in data.get('items',[]) if x.get('date_utc')==today]
  if not stories: raise RuntimeError('No story package found for today.')
  OUTPUT_DIR.mkdir(parents=True,exist_ok=True); count=0
  for story in stories:
   for part in story.get('parts',[]):
    text=' '.join(x.strip() for x in (part.get('hook',''),part.get('narration',''),part.get('cliffhanger','')) if x.strip())
    if not text: raise RuntimeError(f'Empty narration: {part.get("id")}')
    out=OUTPUT_DIR/f'{part["id"]}.wav'; synthesize(voice,text,out,args.length_scale); count+=1
  print(f'Ganji Persian voice files generated: {count}')
 except Exception as e: print(f'ERROR: {e}',file=sys.stderr); return 1
 return 0
if __name__=='__main__': raise SystemExit(main())
