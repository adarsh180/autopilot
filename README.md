# Daily US + India Social Video Automation Bot

A ₹0–₹400/month end-to-end pipeline that discovers daily trending stories across **US and Indian tech, AI, career, and smart money**, scripts an original high-retention Short/Reel, synthesizes natural neural narration, renders a crisp **1080×1920 30fps** vertical video, and auto-publishes to **YouTube Shorts** and **Instagram Reels** by **6:00 PM IST** every day.

## What Makes the Videos High-Quality (Not Messy AI Slides)
- **Remotion Spring-Physics Motion Studio (₹0/mo):** Real React + TypeScript frame-by-frame motion graphics (After Effects / Framer Motion feel) with 6 animated layouts: kinetic hook slams, live rolling stat counters & rising bar charts, split-screen comparisons, animated workflow diagrams with flowing data pulses, 3D-tilted glass cards, and closing brush-stroke takeaways—plus motion-blurred whip-pan transitions.
- **Dual-Market Editorial Angle:** Blends live US feeds (Google Trends US, TechCrunch, The Verge, CNBC, Hacker News) with Indian tech/career feeds (Google Trends India, Economic Times Tech, Livemint) and deduplicates against `data/history.json`.
- **Smart ₹0–₹100/mo Human Voice Routing:** `voice.provider: auto` automatically routes through **ElevenLabs** (supports your own cloned voice via `ELEVENLABS_VOICE_ID`) → **Gemini 2.5 Flash TTS** (natural creator voices, ₹0 free tier / ~₹50–₹90/mo paid) → **Kokoro-82M** (₹0 local neural) → **Edge-TTS** fallback, all broadcast-mastered to `-14 LUFS`.
- **Built-in Sound Design (₹0/mo):** Transition whooshes on whip-pans, snappy UI pops on stat cards, cinematic sub-bass hook hit, and a pulsing 112 BPM studio beat (or drop your own royalty-free `.mp3` files into `assets/music/`).
- **Optional 4K Vertical B-Roll:** Add a free `PEXELS_API_KEY` and Remotion automatically composites smooth sub-pixel-zoomed HD vertical footage behind the motion graphics.

## Quick Start (Local)

```powershell
cd e:\result\social-video-bot
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt

# 1. Test a full video render with ZERO API keys needed:
python main.py --demo

# 2. Copy .env.example -> .env, add your free keys, and dry-run live trends:
copy .env.example .env
python main.py --dry-run

# 3. Render + upload immediately:
python main.py
```

## Free API Keys Setup (~₹0/month)

| Service | Cost | Where to Get It |
| :--- | :--- | :--- |
| **Gemini API** (`gemini-2.5-flash`) | ₹0 (Free tier) | [Google AI Studio](https://aistudio.google.com/apikey) → `GEMINI_API_KEY` |
| **Pexels Video API** (HD 9:16 clips) | ₹0 (Free) | [Pexels API](https://www.pexels.com/api/) → `PEXELS_API_KEY` |
| **Edge-TTS** (US Neural Voices) | ₹0 (Free) | Built-in! No key required. |
| **YouTube Data API v3** | ₹0 (Free quota) | [Google Cloud Console](https://console.cloud.google.com/) → Download `client_secret.json` → run `python scripts/setup_youtube_auth.py` |
| **Instagram Graph API** | ₹0 (Free) | Switch IG to free **Business/Creator** account linked to a Facebook Page → [Meta Developers](https://developers.facebook.com/) → generate long-lived token with `instagram_content_publish`, `instagram_basic`, `pages_show_list` → `IG_USER_ID` & `IG_ACCESS_TOKEN` |

## Daily 6:00 PM IST Automation

### Option A: GitHub Actions (Recommended — ₹0/month, runs in the cloud even when your PC is off)
1. Push `social-video-bot` to a **private or public** GitHub repo (note: for Instagram Reels free staging via GitHub Releases, the repo needs to be public or use `PUBLIC_MEDIA_BASE_URL` on Cloudflare R2 free tier).
2. Add your keys under **Settings → Secrets and variables → Actions**:
   - `GEMINI_API_KEY`
   - `PEXELS_API_KEY`
   - `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`
   - `IG_USER_ID`, `IG_ACCESS_TOKEN`
3. `.github/workflows/daily_publish.yml` automatically triggers at **11:45 UTC (5:15 PM IST)** daily, finishes rendering, waits for **6:00 PM IST**, and publishes to both platforms!

### Option B: Local Windows Scheduler (Free on your PC)
```powershell
.\scripts\setup_windows_schedule.ps1
```

## Important Platform Notes
- **YouTube Unverified App Caveat:** Until your Google Cloud OAuth app completes YouTube's free compliance audit, API uploads default to Private. You can either complete the 1-time audit or keep `YOUTUBE_PRIVACY_STATUS=private` and tap Publish after a 10-second quality check.
- **Custom Music:** Drop royalty-free `.mp3` tracks into `assets/music/` and the bot will randomly pick and auto-duck one underneath your narration.
