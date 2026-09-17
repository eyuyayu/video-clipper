# Video Clipper — Free & Open Source Opus Clip Alternative

Auto-generate vertical short clips from long-form video: download → transcribe →
score highlights → export 9:16 clips. Built only from permissive/free components.

## License stack (all safe for commercial use)
| Component | License |
|---|---|
| yt-dlp | Unlicense |
| faster-whisper / Whisper weights | MIT |
| ffmpeg (Debian repo build, used here) | LGPL-2.1 (no GPL/nonfree flags) |
| This codebase | MIT — do whatever you want with it |

Keep ffmpeg on the default LGPL build (as installed in the Dockerfile). Don't
recompile it with `--enable-gpl`/`--enable-nonfree` if you plan to sell a
closed-source product.

## Architecture
```
frontend/  -> static HTML, deployed on Vercel (free)
backend/   -> FastAPI + yt-dlp + faster-whisper + ffmpeg, deployed on Render (free)
```
Vercel's serverless functions can't run ffmpeg/Whisper (60s timeout, no
persistent process), so the backend needs a real container host. Render's
free web service tier works for light/MVP traffic.

## 1. Push to GitHub
```bash
cd video-clipper
git add .
git commit -m "Initial commit: video clipper MVP"
gh repo create video-clipper --public --source=. --push
# or manually: create repo on github.com, then
# git remote add origin https://github.com/<you>/video-clipper.git
# git branch -M main && git push -u origin main
```

## 2. Deploy backend on Render (free tier)
1. Go to render.com → New → Web Service → connect your GitHub repo.
2. Root directory: `backend`
3. Render auto-detects the Dockerfile.
4. Set env vars:
   - `FRONTEND_ORIGIN` = your Vercel URL (set after step 3)
   - `GROQ_API_KEY` (optional but recommended — see note below)
5. Deploy. Copy the resulting URL, e.g. `https://video-clipper-backend.onrender.com`

**Free-tier RAM note:** Render's free plan gives 512MB RAM. Whisper "tiny"
plus ffmpeg can be tight. If you hit out-of-memory errors, get a free
[Groq API key](https://console.groq.com) and set `GROQ_API_KEY` — this moves
transcription off your server entirely (Groq hosts the model, free tier is
generous), so your 512MB only needs to handle yt-dlp + ffmpeg.

Free web services on Render also sleep after 15 min idle (30-60s cold start
on next request) — expected on free tier, fine for an MVP/portfolio.

## 3. Deploy frontend on Vercel (free tier)
1. Edit `frontend/index.html`, replace `API_BASE` with your Render URL.
2. Go to vercel.com → New Project → import the same GitHub repo.
3. Root directory: `frontend`
4. Framework preset: "Other" (static). Deploy.
5. Copy the Vercel URL and set it as `FRONTEND_ORIGIN` on Render (step 2).

From here on: every `git push` to `main` auto-redeploys both frontend
(Vercel) and backend (Render) — that's your full CI/CD loop.

## 4. Local development
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open `frontend/index.html` directly in a browser, with `API_BASE` pointed
at `http://localhost:8000`.

## Roadmap ideas
- Swap heuristic highlight scoring (`app/pipeline/highlight.py`) for an
  LLM ranker (Groq's free Llama models work well and keep the "free" claim).
- Add face-tracking crop instead of center-crop for 9:16 (see MediaPipe,
  Apache 2.0, or borrow logic from the MIT-licensed `opensource-clipping` repo).
- Move job state from in-memory dict to Redis once traffic grows.
