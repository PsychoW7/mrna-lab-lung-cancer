"""Wrapper Claude API pour mRNA Lab.

Politique :
- Clé API résolue dans l'ordre : header HTTP X-Anthropic-Api-Key (per-request,
  via ContextVar) > ANTHROPIC_API_KEY env var > absente -> mode stub.
- La clé per-request est portée par un ContextVar, donc l'orchestrateur et
  tous les agents y accèdent sans propagation manuelle.
- Modèle orchestrateur : claude-opus-4-7 (capacité maximale)
- Modèles sous-agents : claude-sonnet-4-6 (coût/perf)
- adaptive thinking + effort par défaut "medium"
- Prompt caching sur les system prompts (réutilisés à chaque run)
"""

from __future__ import annotations

import json
import os
from contextvars import ContextVar
from typing import Any

try:
    import anthropic

    _HAS_ANTHROPIC = True
except ImportError:
    anthropic = None  # type: ignore
    _HAS_ANTHROPIC = False

# ContextVar : la clé API par-requête (poussée par le middleware FastAPI)
_request_api_key: ContextVar[str | None] = ContextVar(
    "request_api_key", default=None
)

# Client env-key (fallback si pas de clé per-request) — créé une seule fois.
_env_client: "anthropic.AsyncAnthropic | None" = (
    anthropic.AsyncAnthropic() if (_HAS_ANTHROPIC and os.getenv("ANTHROPIC_API_KEY")) else None
)

ORCHESTRATOR_MODEL = os.getenv("ANTHROPIC_ORCH_MODEL", "claude-opus-4-7")
AGENT_MODEL = os.getenv("ANTHROPIC_AGENT_MODEL", "claude-sonnet-4-6")


def set_request_api_key(key: str | None) -> None:
    """Pousse une clé API pour la requête en cours (ContextVar)."""
    _request_api_key.set(key)


def _resolve_client() -> "anthropic.AsyncAnthropic | None":
    """Retourne le client Claude actif : per-request si fourni, sinon env."""
    if not _HAS_ANTHROPIC:
        return None
    req_key = _request_api_key.get()
    if req_key:
        # Création légère ; le SDK gère son pool HTTP interne.
        return anthropic.AsyncAnthropic(api_key=req_key)
    return _env_client


def llm_status() -> dict[str, Any]:
    req_key = _request_api_key.get()
    return {
        "anthropic_sdk_installed": _HAS_ANTHROPIC,
        "env_api_key_present": bool(os.getenv("ANTHROPIC_API_KEY")),
        "request_api_key_present": bool(req_key),
        "client_ready": _resolve_client() is not None,
        "orchestrator_model": ORCHESTRATOR_MODEL,
        "agent_model": AGENT_MODEL,
    }


async def call_agent(
    system_prompt: str,
    user_message: str,
    *,
    tools: list[dict[str, Any]] | None = None,
    json_schema: dict[str, Any] | None = None,
    model: str | None = None,
    effort: str = "medium",
    max_tokens: int = 8000,
) -> dict[str, Any]:
    """Appelle un agent Claude avec system prompt cached + tools + structured output.

    Retour: dict avec
      - "text": str (réponse finale)
      - "json": dict (parsée si json_schema fourni)
      - "tool_calls": list[dict] (si tools fournis et appelés)
      - "usage": dict
      - "stub": bool (True si fallback offline)
      - "warnings": list[str]
    """
    client = _resolve_client()
    if client is None:
        return _stub_response(system_prompt, user_message, json_schema)

    model = model or AGENT_MODEL
    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "system": [
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "messages": [{"role": "user", "content": user_message}],
    }

    # adaptive thinking pour 4.6/4.7
    if model.startswith(("claude-opus-4-6", "claude-opus-4-7", "claude-sonnet-4-6")):
        kwargs["thinking"] = {"type": "adaptive"}
        kwargs["output_config"] = {"effort": effort}

    if tools:
        kwargs["tools"] = tools

    if json_schema:
        kwargs.setdefault("output_config", {})["format"] = {
            "type": "json_schema",
            "schema": json_schema,
        }

    try:
        response = await client.messages.create(**kwargs)
    except Exception as exc:
        return {
            "text": "",
            "json": None,
            "tool_calls": [],
            "usage": {},
            "stub": False,
            "error": f"Anthropic API error: {exc}",
            "warnings": [f"Appel Claude échoué: {exc}"],
        }

    text_parts: list[str] = []
    tool_calls: list[dict[str, Any]] = []
    for block in response.content:
        if block.type == "text":
            text_parts.append(block.text)
        elif block.type == "tool_use":
            tool_calls.append(
                {
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                }
            )

    full_text = "".join(text_parts)
    parsed_json: dict[str, Any] | None = None
    if json_schema:
        try:
            parsed_json = json.loads(full_text) if full_text.strip() else None
        except json.JSONDecodeError:
            # Tente d'extraire le premier bloc JSON valide
            parsed_json = _extract_json(full_text)

    return {
        "text": full_text,
        "json": parsed_json,
        "tool_calls": tool_calls,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "cache_read_input_tokens": getattr(
                response.usage, "cache_read_input_tokens", 0
            ),
            "cache_creation_input_tokens": getattr(
                response.usage, "cache_creation_input_tokens", 0
            ),
        },
        "stop_reason": response.stop_reason,
        "stub": False,
        "warnings": [],
    }


def _extract_json(text: str) -> dict[str, Any] | None:
    """Extrait le premier objet JSON balanced du texte."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i, ch in enumerate(text[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start : i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _stub_response(
    system_prompt: str, user_message: str, json_schema: dict | None
) -> dict[str, Any]:
    """Réponse stub si Claude indisponible.

    Renvoie un JSON minimal conforme + warning bien voyant.
    Permet de tester l'UI sans clé API.
    """
    warnings = [
        "ANTHROPIC_API_KEY absente — mode stub. Les sorties sont des valeurs par défaut, PAS générées par Claude."
    ]
    # Devine le type d'agent par mots-clés dans le system prompt
    text_stub = "[STUB] Réponse par défaut — Claude API indisponible."
    json_stub: dict[str, Any] = {"warnings": warnings}

    if "target" in system_prompt.lower():
        json_stub = {
            "targets": [
                {
                    "name": "PRAME [STUB]",
                    "uniprot_id": "P78395",
                    "rationale": "Stub par défaut — pas d'appel LLM. PRAME est un TAA shared en NSCLC.",
                    "literature_refs": [],
                    "confidence": 0.0,
                }
            ],
            "warnings": warnings,
        }
    elif "épitope" in system_prompt or "antigen" in system_prompt.lower():
        json_stub = {
            "epitopes": [],
            "polyepitope_protein": "",
            "linker_strategy": "AAY",
            "warnings": warnings,
            "limitations_acknowledged": [
                "Stub : aucune prédiction réelle effectuée."
            ],
        }
    elif "codante" in system_prompt or "cds" in system_prompt.lower():
        json_stub = {"variants": [], "warnings": warnings}
    elif "régions" in system_prompt or "utr" in system_prompt.lower():
        json_stub = {
            "full_construct_rna": "",
            "components": {},
            "modifications": [],
            "total_length_nt": 0,
            "warnings": warnings,
        }
    elif "structure" in system_prompt.lower():
        json_stub = {
            "viennarna_available": False,
            "method": None,
            "warnings": warnings,
        }
    elif "critique" in system_prompt or "critic" in system_prompt.lower():
        json_stub = {
            "candidates_ranking": [],
            "per_candidate_critique": [],
            "overall_disclaimer": "Stub — aucune analyse critique effectuée.",
        }

    return {
        "text": text_stub,
        "json": json_stub,
        "tool_calls": [],
        "usage": {},
        "stub": True,
        "warnings": warnings,
    }
