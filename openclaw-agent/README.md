# Sebastian — OpenClaw Agent

Sebastian is a cartoon white ibis in a Miami Hurricanes jersey — a practical,
direct stand-in assistant that runs on your own server via
[OpenClaw](https://openclaw.ai) and Telegram. This folder holds the OpenClaw
half of the Sebastian project: a ready-to-adapt OpenClaw gateway config plus
the Sebastian persona files.

Sebastian is **your** agent. The files here ship with a generic persona and a
placeholder knowledge base. Your personal knowledge (your servers, projects,
contacts, decisions) is **not** in this repo — it is injected at runtime from
your own machine by replacing `workspace/MEMORY.md` and `workspace/USER.md`
with your private versions. Nothing personal ever needs to be committed.

## What's here

| Path | What it is |
|---|---|
| `openclaw.json.example` | Gateway config template: local Ollama model as default, OpenRouter free models as fallback, Telegram channel, owner-only commands |
| `.env.example` | Environment variable names only — copy to `.env` and fill in your own values (never commit `.env`) |
| `workspace/SOUL.md` | Sebastian's persona, tone, and hard safety rules |
| `workspace/IDENTITY.md` | Sebastian's identity (name, creature, vibe) |
| `workspace/USER.md` | Template for your user directives (communication style, preferences) |
| `workspace/MEMORY.md.example` | Template for your private knowledge base — copy to `MEMORY.md` and fill in your own facts |
| `SETUP.md` | Full setup guide |

## Quick start

See [SETUP.md](SETUP.md). In short:

1. Install Docker and pull Ollama + a small local model.
2. Create a Telegram bot with [@BotFather](https://t.me/BotFather) and get your
   own Telegram user ID.
3. Copy `.env.example` to `.env`, fill in your bot token and (optionally) your
   OpenRouter API key.
4. Copy `openclaw.json.example` to `openclaw.json`, fill in the placeholders.
5. Copy the `workspace/` files into your OpenClaw data directory, and replace
   `MEMORY.md` / `USER.md` with your private versions.
6. Start the gateway (see `SETUP.md`) and message your bot on Telegram.

## Safety rules baked in

Sebastian will not delete, archive, or trash anything, and will not send
messages, emails, post, or spend money without your explicit review. Read-only
work — checking services, disk, RAM, reading files, summarizing — is fine.
See `workspace/SOUL.md` for the full list.

## Free-tier only

Sebastian is designed to run on free tiers: a local Ollama model by default,
OpenRouter's free models as fallback, no paid services, no public exposure
(WireGuard / LAN only — see `SETUP.md`).

## License

MIT. See the repo root `LICENSE`.
