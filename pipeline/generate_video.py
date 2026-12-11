from __future__ import annotations
import argparse,json,re,subprocess,sys,wave,math
from pathlib import Path
import imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
ROOT=Path(__file__).resolve().parents[1]; STORY=ROOT/'artifacts/story_queue.json'; IMAGES=ROOT/'artifacts/images'; AUDIO=ROOT/'artifacts/audio'; OUT=ROOT/'artifacts/videos'
W,H,FPS=1080,1920,24; TARGET=45.0
FONT_CANDIDATES=['/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf','/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
def font(size):
 for p in FONT_CANDIDATES:
  if Path(p).exists(): return ImageFont.truetype(p,size)
 raise RuntimeError('Persian font missing. Install fonts-noto-core.')
def rtl(s): return get_display(arabic_reshaper.reshape(s,{'delete_harakat':False,'support_ligatures':True}))
def duration(path):
 with wave.open(str(path),'rb') as f:return f.getnframes()/f.getframerate()
def sentences(part):
 t=' '.join(x.strip() for x in (part.get('hook',''),part.get('narration',''),part.get('cliffhanger','')) if x.strip())
 return [x.strip() for x in re.split(r'(?<=[.!?؟۔])\s+',t) if x.strip()]
def wrap(text,f,maxw):
 words=text.split(); lines=[]; cur=''
 for word in words:
  test=(cur+' '+word).strip()
  if f.getlength(rtl(test))<=maxw:cur=test
  else:
   if cur:lines.append(cur)
   cur=word
 if cur:lines.append(cur)
 # max two lines; merge overflow intelligently
 while len(lines)>2:
  lines[-2]+=' '+lines[-1]; lines.pop()
 return lines
def subtitle(im,text):
 if not text:return im
 overlay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(overlay); f=font(58); lines=wrap(text,f,900)
 rendered=[rtl(x) for x in lines]; boxes=[d.textbbox((0,0),x,font=f,stroke_width=1) for x in rendered]
 heights=[b[3]-b[1] for b in boxes]; total=sum(heights)+16*(len(lines)-1); pad=28; top=H-300-total-pad*2
 d.rounded_rectangle((48,top,W-48,top+total+pad*2),radius=28,fill=(5,5,8,205),outline=(255,255,255,35),width=2)
 y=top+pad
 for txt,b,h in zip(rendered,boxes,heights):
  tw=b[2]-b[0]; d.text(((W-tw)//2,y),txt,font=f,fill=(255,255,255,255),stroke_width=2,stroke_fill=(0,0,0,230)); y+=h+16
 return Image.alpha_composite(im.convert('RGBA'),overlay).convert('RGB')
def cover(path):
 im=Image.open(path).convert('RGB'); ratio=max(W/im.width,H/im.height); nw,nh=int(im.width*ratio),int(im.height*ratio); im=im.resize((nw,nh),Image.Resampling.LANCZOS); x=(nw-W)//2;y=(nh-H)//2; return im.crop((x,y,x+W,y+H))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--all',action='store_true');args=ap.parse_args()
 try:
  data=json.loads(STORY.read_text(encoding='utf-8')); from datetime import datetime, timezone; today=datetime.now(timezone.utc).strftime('%Y-%m-%d'); stories=[s for s in data.get('items',[]) if s.get('date_utc')==today]; ff=imageio_ffmpeg.get_ffmpeg_exe(); OUT.mkdir(parents=True,exist_ok=True)
  for story in stories:
   for part in story.get('parts',[]):
    pid=part['id']; target=OUT/f'{pid}.mp4'
    if target.exists() and target.stat().st_size>10000: print(f'Skip existing {target.name}');continue
    imgs=[]
    for i in range(1,11):
     p=IMAGES/f'{pid}-scene{i:02d}.jpg'
     if not p.exists():raise FileNotFoundError(f'Missing scene image: {p.name}')
     imgs.append(cover(p))
    aud=AUDIO/f'{pid}.wav'
    if not aud.exists():raise FileNotFoundError(aud)
    raw=duration(aud); factor=raw/TARGET
    if not 0.80<=factor<=1.25: raise RuntimeError(f'{pid} voice length {raw:.1f}s cannot be safely fitted to 45s (required tempo factor {factor:.2f}). Rewrite narration to roughly 40-50 seconds.')
    fitted=AUDIO/f'{pid}-45s.wav'
    subprocess.run([ff,'-y','-i',str(aud),'-filter:a',f'atempo={factor:.6f}','-ar','24000',str(fitted)],check=True,capture_output=True)
    # Confirm fitted audio length within target window.
    fitted_d=duration(fitted)
    if not 40<=fitted_d<=50:raise RuntimeError(f'Fitted narration duration is {fitted_d:.1f}s, not 40-50s.')
    subs=sentences(part); total_frames=round(fitted_d*FPS); frames_per=total_frames/10
    silent=OUT/f'{pid}-silent.mp4'; cmd=[ff,'-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-movflags','+faststart',str(silent)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    # Sentence captions distributed by character count across fitted duration.
    weights=[max(1,len(s)) for s in subs]; totalw=sum(weights); spans=[]; cur=0.0
    for s,w in zip(subs,weights):
     end=cur+fitted_d*w/totalw;spans.append((cur,end,s));cur=end
    try:
     for fi in range(total_frames):
      t=fi/FPS; idx=min(9,int(t/fitted_d*10)); local=(t/fitted_d*10)-idx
      base=imgs[idx].copy(); zoom=1.0+0.035*local; nw,nh=int(W*zoom),int(H*zoom);base=base.resize((nw,nh),Image.Resampling.LANCZOS);base=base.crop(((nw-W)//2,(nh-H)//2,(nw+W)//2,(nh+H)//2))
      # short crossfade at each scene boundary
      if idx>0 and local<0.12:
       alpha=local/0.12;base=Image.blend(imgs[idx-1],base,max(0,min(1,alpha)))
      caption=next((s for a,b,s in spans if a<=t<b),subs[-1] if subs else '')
      frame=subtitle(base,caption);proc.stdin.write(frame.tobytes())
     proc.stdin.close();err=proc.stderr.read().decode(errors='replace');code=proc.wait()
     if code:raise RuntimeError('Video encoding failed: '+err[-1200:])
    finally:
     if proc.poll() is None:proc.kill()
    subprocess.run([ff,'-y','-i',str(silent),'-i',str(fitted),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',str(target)],check=True,capture_output=True);silent.unlink(missing_ok=True);fitted.unlink(missing_ok=True)
    print(f'Created {target.name} | {fitted_d:.1f}s | 10 images | Persian RTL subtitles')
 except Exception as e:print(f'ERROR: {e}',file=sys.stderr);return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
