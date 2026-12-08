# Sebastian — LibreChat agent (publishable template)

This folder holds the **publishable** LibreChat-agent piece of Sebastian: a
stand-in assistant persona that answers from a knowledge base when the user's
main assistant is unavailable. It is a template — it contains **no personal
facts, no secrets, and no personal knowledge base**.

## What is in this folder

| File | What it is |
|---|---|
| `system-prompt.template.md` | The Sebastian persona / system instructions, with `{{placeholders}}` for the user-specific parts. |
| `example-knowledge-brief.md` | A small example of the "current state brief" format, with clearly fake placeholder values. It shows the shape of the brief that gets injected at runtime — it is NOT real data. |
| `agent-config.example.json` | Example LibreChat agent payload (name, provider, model, tools). No IDs, no keys. |
| `patch-agent.example.sh` | Example of how to PATCH an agent's instructions via the LibreChat API. Reads the JWT from the environment — never hard-code one. |
| `SETUP.md` | How to create and configure the agent in LibreChat. |
| `.gitignore` | Keeps `.env` files and local knowledge-base files out of the repo. |

## What is NOT in this repo (on purpose)

- **No personal knowledge base.** The real `kb-*.md` files (chat history,
  durable memory, current-state brief) live on the user's own server and are
  injected into the agent's instructions at runtime by a refresh script.
  They are never committed here.
- **No secrets.** No API keys, tokens, passwords, `.env` files, or account
  IDs. The OpenRouter API key lives only in LibreChat's own config on the
  server.
- **No personal facts.** No home address, claim numbers, email addresses,
  phone numbers, server IPs, or other identifying details. The template uses
  `{{placeholders}}` instead.

## How the runtime injection works

1. The operator keeps their private knowledge files on their own server
   (chat history, memory, current-state brief), redacted to `[redacted]`
   wherever a secret value would appear.
2. A refresh script concatenates:
   `system-prompt.template.md` (with placeholders filled in) + a separator +
   the current-state brief + a condensed digest of the other sources.
3. The result is PATCHed to the LibreChat agent
   (`PATCH /api/agents/<agent-id>`) with a short-lived JWT minted from the
   LibreChat container's own config. Total instructions are kept under
   ~20,000 characters so the model has room to answer.
4. The agent is re-tested with a small set of questions (identity facts, a
   recent decision, a refusal test) to confirm the refresh took effect.

See `SETUP.md` for the full setup, and `example-knowledge-brief.md` for the
brief format.
