"""Sebastian — a stand-in assistant (FastAPI backend).

Proxies chat to OpenRouter (free models) with a local Ollama fallback.
The OpenRouter key lives server-side only, in a mode-600 .env file.
Bind it to localhost or your private network only — never expose it directly to the internet.
"""
import os
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

def _load_prompt(name, example):
    # Personal knowledge is injected at runtime: put your own prompt in
    # system_prompt.txt (git-ignored). The repo ships only generic examples.
    p = BASE_DIR / name
    if not p.exists():
        p = BASE_DIR / example
    return p.read_text(encoding="utf-8")


SYSTEM_PROMPT = _load_prompt("system_prompt.txt", "system_prompt.example.txt")
# Short prompt for the Ollama fallback: the local 3B model on 2 CPU cores
# processes ~9 prompt tokens/sec, so the full prompt would take ~5 minutes
# just to read. The short prompt keeps the fallback usable.
FALLBACK_PROMPT = _load_prompt(
    "system_prompt_short.txt", "system_prompt_short.example.txt"
)

OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openrouter/free")
OPENROUTER_BASE_URL = os.environ.get(
    "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
)
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")

app = FastAPI(title="Sebastian", docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    # Test hook: when true, skip OpenRouter and go straight to Ollama.
    force_fallback: bool = False


class ChatResponse(BaseModel):
    reply: str
    source: str  # "openrouter" or "ollama"
    model: str


async def call_openrouter(messages: list[dict]) -> str:
    url = OPENROUTER_BASE_URL.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": os.environ.get("APP_URL", "http://localhost:8090/"),
        "X-Title": "Sebastian",
    }
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + messages,
        "temperature": 0.7,
        "max_tokens": 1024,
    }
    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


async def call_ollama(messages: list[dict]) -> str:
    url = OLLAMA_URL.rstrip("/") + "/api/chat"
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "system", "content": FALLBACK_PROMPT}] + messages,
        "stream": False,
        "options": {"temperature": 0.7, "num_ctx": 4096, "num_predict": 128},
    }
    async with httpx.AsyncClient(timeout=300.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
    return data["message"]["content"].strip()


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": "sebastian", "time": int(time.time())}


@app.get("/api/status")
async def status():
    result = {"openrouter": "unknown", "ollama": "unknown"}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(OLLAMA_URL.rstrip("/") + "/api/tags")
            result["ollama"] = "ok" if r.status_code == 200 else f"http {r.status_code}"
    except Exception as e:
        result["ollama"] = f"error: {type(e).__name__}"
    result["openrouter_configured"] = bool(OPENROUTER_API_KEY)
    result["openrouter_model"] = OPENROUTER_MODEL
    result["ollama_model"] = OLLAMA_MODEL
    return result


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    msgs = [{"role": m.role, "content": m.content} for m in req.messages]
    # Keep only the last 20 turns to bound context.
    msgs = msgs[-20:]
    if not msgs or not any(m["role"] == "user" for m in msgs):
        raise HTTPException(status_code=400, detail="Need at least one user message.")

    if not req.force_fallback and OPENROUTER_API_KEY:
        try:
            reply = await call_openrouter(msgs)
            return ChatResponse(reply=reply, source="openrouter", model=OPENROUTER_MODEL)
        except Exception as e:
            # Fall through to Ollama; note the failure in the server log only.
            print(f"[sebastian] OpenRouter failed ({type(e).__name__}), falling back to Ollama", flush=True)

    try:
        reply = await call_ollama(msgs)
        return ChatResponse(reply=reply, source="ollama", model=OLLAMA_MODEL)
    except Exception as e:
        print(f"[sebastian] Ollama fallback failed: {type(e).__name__}", flush=True)
        raise HTTPException(
            status_code=502,
            detail="Both OpenRouter and the local Ollama fallback are unreachable right now. Try again in a bit — Go Canes.",
        )
