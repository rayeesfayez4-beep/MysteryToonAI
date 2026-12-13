# MysteryToon AI — Persian Mystery & Horror Shorts

Free-first automated production of one connected Persian mystery story per UTC day, split into three episodes.

## Daily output

- 1 connected story divided into 3 continuous episodes.
- Each episode targets exactly **90 seconds**.
- Each episode uses 12 images, for 36 scene images total.
- Images are prompted from the actual narration beats in order. Prompts explicitly require the named location, person, object and action to be visible; generic unrelated horror scenes are prohibited.
- Main character description is repeated in every prompt to improve visual consistency.
- 3 separate vertical MP4 files at 1080×1920, 24 FPS.
- Ganji Persian narration is synthesized sentence by sentence. Sentence start/end times are saved and used for subtitle synchronization.
- Persian subtitles use Arabic reshaping, bidirectional layout and Vazirmatn when installed, with Noto Arabic fallback.
- The renderer does not cut the narration. If the generated audio cannot be fitted to 90 seconds within a conservative 0.85–1.15 tempo factor, the workflow stops and reports the issue.
- TikTok publishing is manual. No auto-publishing is enabled.

## GitHub setup

1. Upload the repository files to the `main` branch.
2. In **Settings → Secrets and variables → Actions**, create:
   - `CLOUDFLARE_API_TOKEN`
   - `CLOUDFLARE_ACCOUNT_ID`
3. The token needs the Workers AI permission required to run FLUX.1 schnell.
4. In **Settings → Actions → General → Workflow permissions**, enable read and write permissions so the workflow can commit the daily story JSON.
5. Open **Actions → MysteryToon daily story, 90-second episodes, Persian subtitles and 36 scenes** and run it manually.
6. When it completes, open the run and download `mysterytoon-final-videos-90s` from Artifacts. Artifacts are retained for seven days.

## Free-tier behavior

- Image generation uses Cloudflare Workers AI FLUX.1 schnell.
- The workflow requests 30 images per story. The Cloudflare free allocation is limited and may be exhausted before all images are made.
- If quota is exhausted, the workflow fails; it does not purchase more capacity, enable billing or use a paid fallback.
- If the free quota cannot produce all 36 images on a given day, wait for the reset or reduce the image count manually. Do not enable billing unless you independently choose to.

## Persian subtitle design

- Preferred installed font: Noto Sans Arabic (Vazirmatn is used automatically if present).
- Fallback font: Noto Naskh Arabic.
- Text is shaped with `arabic-reshaper` and laid out right-to-left with `python-bidi`.
- Each subtitle is timed against its own sentence audio, rather than distributing captions by character count across the full episode.
- Captions use a dark translucent panel, high contrast, and up to three lines.

## Local validation

```bash
python -m py_compile pipeline/generate_daily.py pipeline/generate_voice.py pipeline/generate_images.py pipeline/generate_video.py
```

A full production run requires the Ganji voice model download and Cloudflare credentials stored as environment variables or GitHub Secrets.
