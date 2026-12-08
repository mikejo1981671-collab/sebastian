#!/usr/bin/env bash
# Example: PATCH a LibreChat agent's instructions via the API.
# This is a shape reference only — adapt the JWT minting to your own
# deployment. NEVER hard-code a JWT, API key, or password in this script.
#
# Usage:
#   LIBRECHAT_URL="http://localhost:3080" \
#   AGENT_ID="agent_..." \
#   JWT_TOKEN="$(your-short-lived-jwt-command)" \
#   ./patch-agent.example.sh instructions.txt
#
# The reference deployment mints a 15-minute JWT inside the LibreChat
# container from its own .env (JWT_SECRET) with a browser User-Agent,
# and sends the PATCH from inside the container. Non-browser API clients
# have triggered temporary account bans, so send a browser User-Agent.
set -euo pipefail

: "${LIBRECHAT_URL:?set LIBRECHAT_URL, e.g. http://localhost:3080}"
: "${AGENT_ID:?set AGENT_ID, e.g. agent_...}"
: "${JWT_TOKEN:?set JWT_TOKEN to a short-lived JWT for the agent owner}"
INSTRUCTIONS_FILE="${1:?pass the built instructions file as \$1}"

python3 - "$INSTRUCTIONS_FILE" <<'PYEOF'
import json, sys
text = open(sys.argv[1], encoding="utf-8").read()
print(f"instructions chars: {len(text)}")
assert len(text) < 20000, "instructions exceed ~20,000 chars — trim the knowledge brief"
json.dump({"instructions": text}, open("/tmp/agent-patch.json", "w", encoding="utf-8"))
PYEOF

curl -sS -X PATCH "${LIBRECHAT_URL}/api/agents/${AGENT_ID}" \
  -H "Authorization: Bearer ${JWT_TOKEN}" \
  -H "Content-Type: application/json" \
  -H "User-Agent: Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36" \
  --data @/tmp/agent-patch.json | head -c 2000
echo
echo "Verify the PATCH landed by reading the agent back (GET /api/agents/${AGENT_ID})"
echo "and confirming the instructions length/content changed."
