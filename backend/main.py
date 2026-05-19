"""FastAPI app pour mRNA Lab.

Endpoints :
- POST /api/run       — lance un pipeline (synchrone, retourne JSON final)
- POST /api/run/stream — lance un pipeline avec SSE streaming
- GET  /api/status    — diagnostic (Claude, ViennaRNA, MHCflurry)
- GET  /api/health
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import AsyncIterator

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from backend.llm import llm_status, set_request_api_key
from backend.models.schemas import RunRequest
from backend.orchestrator import run_pipeline
from backend.tools.mhc_predictor import mhc_available
from backend.tools.viennarna_wrapper import viennarna_available

_API_KEY_HEADER = "x-anthropic-api-key"

app = FastAPI(
    title="mRNA Lab API",
    description="Pipeline éducatif de conception d'ARNm thérapeutique pour le cancer du poumon. SIMULATION — pas un outil clinique.",
    version="0.1.0",
)

# CORS pour dev local Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*", _API_KEY_HEADER],
    expose_headers=["*"],
)


@app.middleware("http")
async def _capture_api_key(request: Request, call_next):
    """Pousse X-Anthropic-Api-Key dans le ContextVar pour la durée de la requête.

    Sécurité :
    - La clé n'est ni journalisée, ni stockée côté serveur au-delà de la requête.
    - Le ContextVar est local à la task asyncio en cours.
    """
    key = request.headers.get(_API_KEY_HEADER)
    if key:
        set_request_api_key(key.strip() or None)
    try:
        return await call_next(request)
    finally:
        set_request_api_key(None)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": "mrna-lab"}


@app.get("/api/status")
async def status() -> dict:
    return {
        "llm": llm_status(),
        "viennarna": viennarna_available(),
        "mhc": mhc_available(),
        "disclaimer": "⚠️ Simulation éducative. Les séquences générées ne sont pas validées biologiquement.",
    }


@app.post("/api/check-key")
async def check_key(
    x_anthropic_api_key: str | None = Header(default=None),
) -> dict:
    """Valide une clé Anthropic en faisant un appel minimal (1 token)."""
    if not x_anthropic_api_key:
        return {"valid": False, "error": "no_key_provided"}
    try:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=x_anthropic_api_key.strip())
        # Ping ultra-léger : on demande 1 token uniquement.
        await client.messages.create(
            model=os.getenv("ANTHROPIC_AGENT_MODEL", "claude-sonnet-4-6"),
            max_tokens=1,
            messages=[{"role": "user", "content": "ok"}],
        )
        return {"valid": True}
    except Exception as exc:
        msg = str(exc)
        # Tronque les messages très verbeux du SDK
        if len(msg) > 200:
            msg = msg[:200] + "…"
        return {"valid": False, "error": msg}


@app.post("/api/run")
async def run_sync(
    request: RunRequest,
    x_anthropic_api_key: str | None = Header(default=None),
) -> dict:
    """Lance le pipeline et retourne uniquement l'événement final."""
    if x_anthropic_api_key:
        set_request_api_key(x_anthropic_api_key.strip() or None)
    try:
        final_event = None
        async for ev in run_pipeline(request):
            if ev["type"] == "final":
                final_event = ev
                break
        return final_event or {"type": "error", "data": {"error": "no_final_event"}}
    finally:
        set_request_api_key(None)


@app.post("/api/run/stream")
async def run_stream(
    request: RunRequest,
    x_anthropic_api_key: str | None = Header(default=None),
) -> EventSourceResponse:
    """Lance le pipeline en streaming SSE.

    La clé API est capturée ici puis repoussée dans le ContextVar à chaque
    itération du générateur, car le middleware HTTP réinitialise le ContextVar
    avant que l'asyncgen ne soit consommé.
    """
    captured_key = (x_anthropic_api_key or "").strip() or None

    async def event_gen() -> AsyncIterator[dict]:
        # Re-pousse la clé à chaque entrée dans le générateur (le contexte SSE
        # est une task asyncio distincte).
        set_request_api_key(captured_key)
        try:
            async for ev in run_pipeline(request):
                set_request_api_key(captured_key)  # robustesse cross-await
                yield {
                    "event": ev["type"],
                    "data": json.dumps(ev, default=str),
                }
        except asyncio.CancelledError:
            yield {"event": "cancelled", "data": json.dumps({"type": "cancelled"})}
        except Exception as exc:
            yield {
                "event": "error",
                "data": json.dumps(
                    {"type": "error", "data": {"error": str(exc)}}
                ),
            }
        finally:
            set_request_api_key(None)

    return EventSourceResponse(event_gen())


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=True,
    )
