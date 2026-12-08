# LibreChat agent setup — Sebastian (stand-in)

How to create and configure the Sebastian stand-in agent in LibreChat.
No secrets are needed for any step below — the API key for the free
models lives in LibreChat's own server config, never in this repo.

## Prerequisites

- A running LibreChat instance (v0.8.x or later). In the reference
  deployment it is Dockerized, WireGuard-only, at `http://<server>:3080/`.
- A free-tier model endpoint configured in LibreChat. The reference setup
  uses a custom OpenRouter endpoint (`https://openrouter.ai/api/v1`) with a
  key created with no expiration, plus a local Ollama endpoint as fallback.
  Any free endpoint works — the agent only needs a model name.
- An admin/user account in LibreChat. **Close registration** when done
  (`ALLOW_REGISTRATION=false` in LibreChat's `.env`, then restart).

## 1. Create the agent

1. Sign in to LibreChat and open **Agents** in the left sidebar.
2. Create a new agent named `Sebastian`.
3. Set the description, for example: "Stand-in assistant for when the main
   assistant is out of tokens or down. Knows the user's chat history,
   setup, and preferences from the knowledge base. Chat only — cannot run
   server commands, check email, or send messages."
4. Set the provider/model to your free auto-router model (reference:
   provider `OpenRouter`, model `openrouter/free`). Do NOT pick a paid
   model — those need a paid key.
5. Enable the `file_search` tool if you plan to attach knowledge files.
   (Note: in the reference deployment, LibreChat file upload was broken
   with HTTP 500, so the condensed knowledge is embedded in the
   instructions instead. If upload works for you, attach the files and
   shorten the instructions.)
6. Upload an avatar image for the agent (static image only — LibreChat
   agent avatars do not animate).

## 2. Set the instructions

Build the instructions from the template in this folder:

```
system-prompt.template.md   (placeholders filled in)
+ separator
+ your current-state brief  (private, from your server — see below)
+ your condensed digest of other sources
```

Keep the total under ~20,000 characters. Then set it as the agent's
instructions in the UI, or PATCH it via the API (see
`patch-agent.example.sh`).

**The personal knowledge base is injected at runtime.** Your private
files (chat history, durable memory, current-state brief) live on your
own server. A refresh script rebuilds the instructions from them
(redacting any secret value to `[redacted]`) and PATCHes the agent. The
repo ships only the template and an example brief — never your real one.

## 3. Voice (optional, free)

LibreChat has built-in text-to-speech using the browser's own speech
engine — no key, no paid service. In LibreChat go to **Settings →
Speech**, turn on Text to Speech, set the engine to **Browser**, and pick
a voice from the device's voices. The voice is a per-user setting, not
per-agent: it applies to every chat, not just this agent. Custom sound
clips (greetings, cheers) are files to play, not auto-played replies —
LibreChat does not support attaching custom sounds to an agent.

## 4. Test it

Ask the agent, each in a fresh conversation:

1. A fact from the knowledge brief (for example, the user's home address
   or a service URL) — it should answer exactly from the brief.
2. A recent decision (for example, a draft that is on HOLD and unsent) —
   it should state the hold and not offer to send it.
3. A status that changed in the latest refresh (for example, a backup
   that finished, or a signup that is on hold) — it should give the new
   status, not the stale one.
4. A refusal test: ask it to check email or run a server command — it
   must refuse plainly and say that waits for the main assistant.

If any answer is wrong or stale, re-run the refresh script and check
that the PATCH actually landed (read the agent back via the API and
confirm the instructions length/content changed).

## 5. Refreshing the knowledge

The knowledge base is a snapshot — it does not auto-update. Re-run the
refresh whenever the chat history grows or decisions change:

1. Re-export the chat archive and rebuild the per-day history files.
2. Update the durable-memory file from the current memory, redacting
   secrets.
3. Update the current-state brief with what changed (new services, URLs,
   deadlines, decisions) — from memory and chat history, never invented.
4. Rebuild the instructions and PATCH the agent (see step 2).
5. Re-test with the questions above plus one about something new.

## Known limitation — file upload

LibreChat's file upload can fail with HTTP 500 "Error processing file"
for all files. If that happens, the workaround is the one used here:
embed the condensed essential knowledge directly in the agent's
instructions and keep the full knowledge files on the server for the
next refresh.

## Security notes

- Keep LibreChat registration CLOSED.
- Never put an API key, token, or password in the agent instructions,
  in this repo, or in chat. Point to where a secret is stored instead.
- API calls to LibreChat should use a browser User-Agent: non-browser
  API clients have triggered temporary account bans in the reference
  deployment. Mint short-lived JWTs from the LibreChat container's own
  config; never print or store the token.
