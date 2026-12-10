# MysteryToon AI — Cloud Edition (Free-first MVP)

A starter cloud project for Persian mystery-story content. This first version
sets up a Streamlit dashboard, a scheduled GitHub Actions workflow, and a
Hugging Face Gradio compute placeholder.

## Important: what this version does and does not do

**Working in this MVP**
- Streamlit dashboard for the project status.
- Daily GitHub Actions schedule at 10:00 Afghanistan time; it prepares up to three story packages together.
- Generates up to three Persian mystery-story packages per UTC day.
- Stores generated story metadata in the Git repository.
- No payment method, paid API, auto-upgrade, or paid hardware is configured.

**Not implemented yet**
- AI-generated images or animated video.
- Persian text-to-speech.
- Word-timed subtitles and final MP4 rendering.
- TikTok publishing.
These require selecting and testing compatible free models/services and, for
TikTok, approval for the official Content Posting API. Do not treat this MVP
as a finished autonomous video publisher.

## Deploy the dashboard to Render (Free)

1. Create a GitHub repository for this project and upload all files.
2. Sign in to Render and connect the repository.
3. Create a Web Service and select the **Free** instance.
4. Render can read `render.yaml`; confirm the plan says **Free** before deploying.
5. Do not add a payment method or upgrade the service.

Render Free web services sleep after inactivity and have an ephemeral filesystem.
The GitHub repository is the initial record store; do not store important assets
only on the Render filesystem.

## Enable scheduled story generation

1. In GitHub, open the repository's **Settings → Actions → General**.
2. Under Workflow permissions, allow **Read and write permissions**.
3. Ensure Actions are enabled for the repository.
4. Open **Actions → MysteryToon daily story packages** and run it once manually.
5. Check `artifacts/story_queue.json` for the generated story packages.

The schedule uses a UTC cron time corresponding to 10:00 Afghanistan time (UTC+4:30).
GitHub scheduled workflows may be delayed and are not guaranteed to start at
the exact minute. GitHub Actions is used for lightweight story-package tasks,
not GPU video generation.

## Hugging Face

The `hf_space/` folder is a Gradio placeholder. Create a new Gradio Space and
upload the two files from that folder. Keep hardware on the free option only.
The Space does not generate videos yet. Free ZeroGPU quota is limited and is
not enough to promise three complete AI animations per day.

## Local test (Windows)

```bat
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python pipeline\generate_daily.py
streamlit run app.py
```

## Free-only safety rules

- No paid API keys are required.
- No payment method is required by the code.
- No paid hardware is selected.
- If a free quota is exhausted, stop or defer the job; never purchase credits.
- Review platform billing pages before confirming any deployment choice.
