# Sebastian (OpenClaw agent) — Setup

Run your own Sebastian on a small VPS with Docker, a local Ollama model, and
Telegram. Free-tier only, no public exposure.

## What you need

- A Linux server with Docker (2 CPU cores / 4 GB RAM is enough for the small
  local model; more is nicer).
- A Telegram account.
- Optional: an [OpenRouter](https://openrouter.ai) account + API key for free
  cloud models as fallback. Free tier, no card.
- Optional: a private network (WireGuard / Tailscale / LAN) so the gateway is
  not exposed to the internet. **Do not expose the gateway publicly.**

## 1. Ollama (local model)

```bash
docker run -d --name ollama --restart unless-stopped \
  -p 127.0.0.1:11434:11434 -p <your-private-ip>:11434:11434 \
  -v ollama-data:/root/.ollama \
  ollama/ollama

docker exec ollama ollama pull qwen2.5:3b
```

Small-model note: on a 2-core box, `qwen2.5:3b` is slow but workable. Do not
pull a 7B+ model on a tight box. `num_ctx` 16384 in the config keeps OpenClaw's
prompts (plus the persona and knowledge files) inside the context window —
8192 was too small and caused `prompt is longer than the context length`
errors on the hourly heartbeat.

## 2. Telegram bot

1. Message [@BotFather](https://t.me/BotFather) on Telegram, send `/newbot`,
   follow the prompts. Save the bot token.
2. Message [@userinfobot](https://t.me/userinfobot) (or equivalent) to get your
   own Telegram numeric user ID. This is the owner ID — only this user may
   run commands.

## 3. Config + environment

On your server, pick a data directory, e.g. `/root/openclaw/data`:

```bash
mkdir -p /root/openclaw/data/workspace
cp openclaw.json.example /root/openclaw/data/openclaw.json
cp .env.example /root/openclaw/.env
cp workspace/SOUL.md workspace/IDENTITY.md workspace/USER.md \
   /root/openclaw/data/workspace/
cp workspace/MEMORY.md.example /root/openclaw/data/workspace/MEMORY.md
chmod 600 /root/openclaw/data/openclaw.json /root/openclaw/.env \
  /root/openclaw/data/workspace/MEMORY.md
```

Edit `/root/openclaw/data/openclaw.json`:

- `models.providers.ollama.baseUrl` — your Ollama URL.
- `commands.ownerAllowFrom` — `telegram:<your-telegram-user-id>`.

Edit `/root/openclaw/.env`:

- `TELEGRAM_BOT_TOKEN` — the token from BotFather.
- `OPENCLAW_GATEWAY_TOKEN` — pick a long random string (gateway auth).
- `OLLAMA_BASE_URL` — same Ollama URL as above.
- `OPENROUTER_API_KEY` — your OpenRouter key (optional; leave empty to run
  local-only, and remove the `openrouter` provider + fallbacks from the config).

Now edit the workspace files with your own details:

- `workspace/USER.md` — your communication style and preferences.
- `workspace/MEMORY.md` — your servers, services, projects, open items, key
  facts. **This file stays on your machine. Never commit your real one.**
  Keep it small (a few thousand words) so it fits in the 16384 context window
  alongside the prompt and conversation.

Back up before editing later: `cp openclaw.json openclaw.json.bak-<date>`.

## 4. Start the gateway

```bash
docker run -d --name openclaw --restart unless-stopped \
  --env-file /root/openclaw/.env \
  -e OPENCLAW_CONFIG_PATH=/home/node/.openclaw/openclaw.json \
  -e OPENCLAW_HOME=/home/node \
  -e OPENCLAW_STATE_DIR=/home/node/.openclaw \
  -e OPENCLAW_WORKSPACE_DIR=/home/node/.openclaw/workspace \
  -e OPENCLAW_CONFIG_DIR=/home/node/.openclaw \
  -v /root/openclaw/data:/home/node/.openclaw \
  --add-host host.docker.internal:host-gateway \
  -p 127.0.0.1:18789:18789 -p <your-private-ip>:18789:18789 \
  ghcr.io/openclaw/openclaw:2026.9.6 \
  node dist/index.js gateway --bind lan --port 18789
```

Check it:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:18789/
docker logs openclaw --tail 20
```

You should see `agent model: ollama/qwen2.5:3b`, the Telegram provider
starting with your bot's username, and no `SECRETS_OWNER_UNAVAILABLE` errors.
(The gateway listens on the control UI port 18789; it is for you on your
private network, not for the public internet.)

## 5. Test it

Message your bot on Telegram. Try:

> Who are you?

then a real task:

> Check this server: run df -h and free -h and tell me the disk free space and RAM.

Sebastian should answer as himself and report the live numbers. Verify them
against your own `df -h` / `free -h` — the numbers must match.

## 6. Changing the config or environment later

- **Config changes** (`openclaw.json`, workspace files): the gateway hot-reloads
  config changes, but a full restart is the reliable path:
  `docker restart openclaw`, then check the logs.
- **Environment changes** (`.env`): `docker restart` does **not** re-read the
  env file — variables are baked in at container creation. After editing
  `.env`, recreate the container (`docker stop openclaw && docker rm openclaw`
  and re-run the `docker run` command above). The data directory is a volume,
  so state, sessions, and config survive the recreate.

## Models

- **Default / fallback:** local Ollama `qwen2.5:3b` (`num_ctx` 16384).
- **Fallbacks:** OpenRouter free models — `openrouter/free` (auto-router),
  then `google/gemma-4-31b-it:free`. OpenRouter's free list changes over time;
  verify against the live `/models` API and update the config if a model
  leaves the free tier.
- Never configure a paid model. If a model needs a paid key, it doesn't belong
  here.

## Troubleshooting

- `prompt is longer than the context length` (400 from Ollama): raise
  `num_ctx` (16384 works for the default persona + a few-KB knowledge base) or
  shrink `MEMORY.md`.
- `SECRETS_OWNER_UNAVAILABLE ... provider:openrouter`: the container was
  started before `OPENROUTER_API_KEY` was in `.env` — recreate the container
  (step 6), don't just restart it.
- Bot doesn't reply: check `docker logs openclaw` for the Telegram provider
  starting, confirm the owner ID in `commands.ownerAllowFrom`, and confirm the
  bot token.
- Gateway unhealthy / OOM: check `docker stats` and host `free -h`; the small
  model plus the gateway fits in ~4 GB, but little else alongside it.
