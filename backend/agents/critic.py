"""Agent critique — synthèse + ranking des candidats.

Appel LLM pur (Claude synthétise, identifie blind spots, classe).
"""

from __future__ import annotations

import json
from typing import Any

from backend.llm import call_agent
from backend.models.schemas import (
    CandidateCritique,
    CriticOutput,
    MRNACandidate,
)
from backend.prompts import load_prompt

_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "candidates_ranking": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "composite_score": {"type": "number"},
                    "rank": {"type": "integer"},
                    "rationale": {"type": "string"},
                },
                "required": ["id", "composite_score", "rank"],
                "additionalProperties": True,
            },
        },
        "per_candidate_critique": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "strengths": {"type": "array", "items": {"type": "string"}},
                    "weaknesses": {"type": "array", "items": {"type": "string"}},
                    "blind_spots": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "would_a_pi_approve": {"type": "string"},
                },
                "required": [
                    "id",
                    "strengths",
                    "weaknesses",
                    "blind_spots",
                    "would_a_pi_approve",
                ],
                "additionalProperties": False,
            },
        },
        "overall_disclaimer": {"type": "string"},
    },
    "required": [
        "candidates_ranking",
        "per_candidate_critique",
        "overall_disclaimer",
    ],
    "additionalProperties": False,
}


def _summarize_candidate(c: MRNACandidate) -> dict[str, Any]:
    """Résumé compact d'un candidat pour le prompt critic."""
    return {
        "id": c.candidate_id,
        "strategy": c.strategy,
        "target": c.target.name if c.target else None,
        "uniprot": c.target.uniprot_id if c.target else None,
        "n_epitopes": len(c.antigen.epitopes) if c.antigen else 0,
        "epitope_ic50_summary": [
            {"seq": e.sequence, "ic50": e.ic50_nm, "score": e.qualitative_score}
            for e in (c.antigen.epitopes if c.antigen else [])
        ],
        "cai": c.cds.cai if c.cds else None,
        "gc_global": c.cds.gc_content_global if c.cds else None,
        "cds_issues": c.cds.issues if c.cds else [],
        "construct_length": c.construct.total_length_nt if c.construct else 0,
        "construct_warnings": c.construct.warnings if c.construct else [],
        "viennarna_available": (
            c.structure.viennarna_available if c.structure else False
        ),
        "mfe_global": (
            c.structure.global_mfe_kcal_mol if c.structure else None
        ),
        "kozak_accessibility": (
            c.structure.kozak_accessibility if c.structure else None
        ),
        "hotspots": c.structure.hotspots_unstable if c.structure else [],
    }


async def run_critic(candidates: list[MRNACandidate]) -> CriticOutput:
    if not candidates:
        return CriticOutput(
            candidates_ranking=[],
            per_candidate_critique=[],
            overall_disclaimer="Aucun candidat à critiquer.",
        )

    summaries = [_summarize_candidate(c) for c in candidates]
    user_msg = (
        f"Candidats à analyser :\n\n```json\n{json.dumps(summaries, indent=2)}\n```\n\n"
        "Produis un ranking + critique pour chacun. Sois sévère sur les blind spots."
    )

    result = await call_agent(
        system_prompt=load_prompt("critic"),
        user_message=user_msg,
        json_schema=_OUTPUT_SCHEMA,
        effort="high",
        max_tokens=6000,
    )

    data = result.get("json") or {
        "candidates_ranking": [],
        "per_candidate_critique": [],
        "overall_disclaimer": "Critic agent indisponible — analyse non générée.",
    }

    return CriticOutput(
        candidates_ranking=list(data.get("candidates_ranking", [])),
        per_candidate_critique=[
            CandidateCritique(**c) for c in data.get("per_candidate_critique", [])
        ],
        overall_disclaimer=data.get("overall_disclaimer", ""),
    )
