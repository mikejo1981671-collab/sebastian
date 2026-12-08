# Sebastian — standalone Hurricanes assistant app

A small, self-hosted chat app: a FastAPI backend proxies chat to
[OpenRouter](https://openrouter.ai/) free models, with a local
[Ollama](https://ollama.com/) model as fallback. Dark Miami Hurricanes theme
(dark green `#005030`, orange `#F47321`), a chat box, an optional sound
button, an animated ibis avatar, and per-reply speak buttons. Free-tier only,
no paid services, no public exposure by default.

Sebastian is a **chat-only stand-in assistant**: he answers from what the main
assistant already knows. He cannot run server commands, check email, send
messages, or access accounts — those jobs wait for the main assistant.

## Quick start

```bash
# 1. Copy the example env and add your OpenRouter key (free tier, no card).
cp .env.example .env
#    edit .env: OPENROUTER_API_KEY=sk-or-v1-...

# 2. Add your personal knowledge (optional but recommended).
#    Copy the example prompt and fill in your own facts — or leave the
#    example in place and Sebastian will run on the generic persona.
cp system_prompt.example.txt system_prompt.txt
#    edit system_prompt.txt
#    The Ollama fallback uses a SHORT prompt (the local 3B model is slow):
cp system_prompt_short.example.txt system_prompt_short.txt
#    edit system_prompt_short.txt (same facts, condensed)

# 3. Build and run (binds to localhost only — put it behind WireGuard/Tailscale
#    or a reverse proxy; never expose it directly to the internet).
docker build -t sebastian:latest .
docker run -d --name sebastian --restart unless-stopped \
  --env-file .env -p 127.0.0.1:8090:8000 sebastian:latest

# 4. Open http://127.0.0.1:8090/
```

## Configuration (`.env`)

| Variable | Default | Notes |
|---|---|---|
| `OPENROUTER_API_KEY` | _(required)_ | Free-tier key from openrouter.ai. Kept server-side only, never sent to the browser. |
| `OPENROUTER_MODEL` | `openrouter/free` | Auto-router over OpenRouter's free models. |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | Override to test the Ollama fallback (e.g. point it somewhere unreachable). |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Local Ollama endpoint used when OpenRouter fails. |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Small local model; don't pull a 7B model on a tight box. |
| `APP_URL` | `http://localhost:8090/` | Sent as the HTTP-Referer to OpenRouter. |

## How the fallback works

`POST /api/chat` tries OpenRouter first. On any failure (network error,
non-2xx, timeout) it falls back to Ollama `/api/chat` with the same system
prompt and conversation. If both fail it returns HTTP 502. The reply JSON
includes `source` (`openrouter` or `ollama`) and the `model` used, so the UI
can show which backend answered.

`POST /api/chat` also accepts `"force_fallback": true` to skip OpenRouter and
go straight to Ollama — handy for testing the fallback path.

## Endpoints

| Route | Purpose |
|---|---|
| `GET /` | The chat UI (single page). |
| `GET /api/health` | `{"status": "ok"}` liveness check. |
| `GET /api/status` | Ollama reachability + which models are configured. |
| `POST /api/chat` | `{"messages": [{"role": "user", "content": "..."}]}` → `{"reply", "source", "model"}`. |

## Files

```
standalone-app/
├── app.py                    # FastAPI backend (OpenRouter + Ollama fallback)
├── Dockerfile                # python:3.12-slim, uvicorn
├── system_prompt.example.txt # Generic persona — copy to system_prompt.txt and personalize
├── system_prompt_short.example.txt # Short persona for the Ollama fallback — copy to system_prompt_short.txt
├── .env.example              # Placeholder env (copy to .env, never commit the real one)
├── README.md                 # This file
└── static/
    ├── index.html            # Chat UI (Hurricanes theme, sound + speak buttons)
    ├── avatar.png            # Sebastian the ibis avatar (static fallback)
    ├── sebastian-animated.gif # Animated avatar (bob loop; falls back to avatar.png)
    ├── sebastian-animated.mp4 # 10s waving/bobbing clip (plays on tap)
    └── sounds/               # Optional Canes sound clips (MP3)

## Animated avatar & speak buttons

- The header avatar is the animated GIF (`sebastian-animated.gif`, 8-frame
  bob loop). If it fails to load, the static `avatar.png` is used instead.
- **Watch Sebastian wave**: tap the avatar (or the button under it) to show
  and play the 10-second `sebastian-animated.mp4` clip. This animation lives
  only in this standalone app — it is not live inside LibreChat.
- **Speak**: every Sebastian reply has a 🔊 Speak button that reads the reply
  aloud with the browser's built-in speech (Web Speech API, free, no key).
  It is one-way read-aloud using the device's generic voices — NOT a
  Sebastian voice and NOT a live two-way voice call. No auto-play by default;
  tap again to stop.
```

## Privacy: what is NOT in this repo

- No API keys, tokens, or passwords. The real `.env` is git-ignored.
- No personal knowledge base. Your real `system_prompt.txt` (addresses,
  claim numbers, emails, account details) lives only on your server and is
  injected at runtime. This repo ships a placeholder prompt instead.
- The avatar and sounds are generic app assets with no personal data.

## Part of the Sebastian project

This standalone app is one piece of Sebastian. The same persona also runs as
an agent inside LibreChat and as an OpenClaw agent — see the repo root README.
