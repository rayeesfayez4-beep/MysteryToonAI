# MysteryToon AI — Persian Horror Shorts

Daily automated production of **one connected Persian mystery story**, split into **three continuous episodes**. Each episode is designed for a vertical 9:16 short video with ten scene images, a separate Persian male Ganji narration track, and Persian right-to-left subtitles.

## Daily output

- 1 connected story per UTC day (duplicate runs for the same day are skipped).
- 3 connected episodes, each with a hook, narration and cliffhanger.
- 10 separate scene prompts/images per episode (30 images total).
- 3 separate MP4 files, one per episode.
- Target duration: about 45 seconds per episode; the renderer checks the final audio duration is 40–50 seconds and stops rather than silently producing an out-of-spec video.
- Calm, slower, mysterious Ganji narration. Processing prioritizes natural voice quality; it does not promise studio-grade voice acting.
- Noto Arabic/Persian font, Arabic reshaping and bidirectional layout for connected Persian letters and RTL subtitles.
- TikTok publishing is manual. No auto-publishing is enabled.

## GitHub setup

1. Upload the repository files to the `main` branch.
2. In **Settings → Secrets and variables → Actions**, create repository secrets:
   - `CLOUDFLARE_API_TOKEN`
   - `CLOUDFLARE_ACCOUNT_ID`
3. The token needs the Workers AI permission required to run the FLUX.1 schnell model. Never commit or share the token.
4. In **Settings → Actions → General → Workflow permissions**, enable read and write permissions so the workflow can commit the daily story JSON.
5. Open **Actions → MysteryToon daily story, voice, 30 images and 3 videos** and run it manually for the first test.
6. When it completes, open the run and download `mysterytoon-final-videos` from Artifacts. Artifacts are retained for seven days.

## Important free-tier behavior

- Image generation uses Cloudflare Workers AI FLUX.1 schnell.
- No paid fallback, auto-upgrade, payment method, or paid service is configured by this project.
- Free quota and availability are controlled by Cloudflare and can change. If the quota is exhausted, the workflow fails; it does not purchase more capacity.
- Thirty image requests may exceed the available free daily quota on some accounts. If that happens, reduce production or wait for quota reset; do not enable billing unless you independently choose to.

## Persian subtitle requirements

The workflow installs `fonts-noto-core`. The renderer uses `arabic-reshaper` and `python-bidi` to shape Persian glyphs and arrange RTL text. Subtitles are limited to two lines with a dark translucent background. Always inspect the first test MP4 on a phone before relying on daily production.

## Local syntax check

```bash
python -m py_compile pipeline/generate_daily.py pipeline/generate_voice.py pipeline/generate_images.py pipeline/generate_video.py
```

A full local render also requires the Ganji model download and Cloudflare credentials for image generation.
