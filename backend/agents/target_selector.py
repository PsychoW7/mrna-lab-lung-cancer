"""Agent de sélection de cible thérapeutique.

Approche hybride :
- Côté déterministe : consulte le catalogue TAA et les mutations driver
  selon la stratégie demandée.
- Côté LLM : Claude justifie le choix avec rationale + références.
"""

from __future__ import annotations

import json
from typing import Any

from backend.llm import call_agent
from backend.models.schemas import (
    PatientProfile,
    Target,
    TargetSelectorOutput,
)
from backend.prompts import load_prompt
from backend.tools.ncbi import ncbi_fetch_protein
from backend.tools.reference_data import (
    NSCLC_DRIVER_MUTATIONS,
    SHARED_TAA_NSCLC,
    cosmic_mutation_frequency,
)
from backend.tools.uniprot import uniprot_lookup

# JSON Schema strict pour la sortie
_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "targets": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "uniprot_id": {"type": ["string", "null"]},
                    "rationale": {"type": "string"},
                    "literature_refs": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "confidence": {"type": "number"},
                },
                "required": ["name", "rationale", "confidence"],
                "additionalProperties": True,
            },
        },
        "warnings": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["targets", "warnings"],
    "additionalProperties": False,
}


async def run_target_selector(
    strategy: str,
    patient: PatientProfile,
) -> TargetSelectorOutput:
    """Sélectionne la cible thérapeutique."""

    # 1. Préparer le contexte factuel selon la stratégie (déterministe)
    context_payload: dict[str, Any] = {
        "strategy": strategy,
        "patient": patient.model_dump(),
    }

    if strategy == "shared_TAA":
        context_payload["taa_catalog"] = [
            {
                "name": name,
                "uniprot_id": info["uniprot_id"],
                "full_name": info["full_name"],
                "expression_pattern": info["expression_pattern"],
                "applicable": patient.cancer_subtype
                in info["associated_subtypes"],
                "literature_refs": info["literature_refs"],
                "rationale_short": info["rationale_short"],
                "confidence_published": info["confidence"],
            }
            for name, info in SHARED_TAA_NSCLC.items()
        ]
    elif strategy == "personalized_neoantigen":
        # Patient a fourni mutations ? sinon utiliser les plus fréquentes
        if patient.driver_mutations:
            muts = [
                {"id": m, **NSCLC_DRIVER_MUTATIONS.get(m, {})}
                for m in patient.driver_mutations
                if m in NSCLC_DRIVER_MUTATIONS
            ]
            context_payload["patient_mutations"] = muts
        else:
            # Default : mutations les plus fréquentes du sous-type
            freq_field = (
                "frequency_adeno"
                if "adenocarcinoma" in patient.cancer_subtype
                else "frequency_squamous"
            )
            ranked = sorted(
                NSCLC_DRIVER_MUTATIONS.items(),
                key=lambda kv: -kv[1].get(freq_field, 0.0),
            )
            context_payload["default_top_mutations"] = [
                {"id": k, **v} for k, v in ranked[:5]
            ]
            context_payload["default_marker"] = (
                "[DEFAULT - patient n'a pas fourni de mutations driver, "
                "utilisation des plus fréquentes du sous-type]"
            )
    elif strategy == "tumor_suppressor_replacement":
        # Récupère TP53 sauvage via UniProt
        try:
            tp53 = await uniprot_lookup("P04637")
            context_payload["tp53_data"] = tp53
        except Exception as exc:
            context_payload["tp53_error"] = str(exc)

    user_msg = (
        "Contexte factuel à utiliser pour ta décision (ne pas inventer au-delà) :\n\n"
        f"```json\n{json.dumps(context_payload, indent=2)}\n```\n\n"
        "Sélectionne la cible thérapeutique et retourne UNIQUEMENT le JSON "
        "conforme au schéma de sortie."
    )

    sys_prompt = load_prompt("target_selector")
    result = await call_agent(
        system_prompt=sys_prompt,
        user_message=user_msg,
        json_schema=_OUTPUT_SCHEMA,
        effort="medium",
        max_tokens=4000,
    )

    output_data = result.get("json") or {"targets": [], "warnings": []}
    warnings = list(output_data.get("warnings", []))
    warnings.extend(result.get("warnings", []))

    # Enrichir avec la séquence protéique pour la cible primaire (déterministe)
    targets = [Target(**t) for t in output_data.get("targets", [])]
    for tgt in targets:
        if tgt.uniprot_id and not tgt.protein_sequence:
            try:
                up = await uniprot_lookup(tgt.uniprot_id)
                if up.get("sequence"):
                    tgt.protein_sequence = up["sequence"]
            except Exception as exc:
                warnings.append(f"UniProt lookup échec {tgt.uniprot_id}: {exc}")

    return TargetSelectorOutput(targets=targets, warnings=warnings)
