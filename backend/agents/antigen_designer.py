"""Agent de design d'épitopes immunogéniques.

Pipeline :
1. sliding window 9-mers sur la protéine cible (déterministe)
2. scoring MHC-I via MHCflurry ou heuristique naïve (déterministe)
3. LLM Claude pour décider de la stratégie polyépitope (linker, sélection)
"""

from __future__ import annotations

import json
from typing import Any

from backend.llm import call_agent
from backend.models.schemas import (
    AntigenDesignerOutput,
    Epitope,
    Target,
)
from backend.prompts import load_prompt
from backend.tools.mhc_predictor import (
    mhc_available,
    score_epitopes,
    sliding_window,
)

_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "selected_epitope_indices": {
            "type": "array",
            "items": {"type": "integer"},
        },
        "linker_strategy": {
            "type": "string",
            "enum": ["AAY", "GS", "none"],
        },
        "rationale": {"type": "string"},
        "warnings": {"type": "array", "items": {"type": "string"}},
        "limitations_acknowledged": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "selected_epitope_indices",
        "linker_strategy",
        "rationale",
        "warnings",
        "limitations_acknowledged",
    ],
    "additionalProperties": False,
}


async def run_antigen_designer(
    target: Target,
    hla: str,
    mutation_position: int | None = None,
    top_n: int = 10,
) -> AntigenDesignerOutput:
    """Design d'un polyépitope à partir d'une cible protéique."""

    if not target.protein_sequence:
        return AntigenDesignerOutput(
            epitopes=[],
            polyepitope_protein="",
            linker_strategy="AAY",
            warnings=[
                f"Cible {target.name} sans séquence protéique — impossible de générer des épitopes."
            ],
            limitations_acknowledged=["Pas de séquence à analyser."],
        )

    # 1. Définir la zone d'intérêt
    protein = target.protein_sequence
    if mutation_position is not None:
        # Néoantigène : fenêtre ±8 autour de la mutation
        start = max(0, mutation_position - 8 - 1)
        end = min(len(protein), mutation_position + 8)
        region = protein[start:end]
        region_offset = start
    else:
        # TAA : toute la protéine (mais on garde un cap pour temps de calcul)
        region = protein[:600]
        region_offset = 0

    # 2. Générer 9-mers et scorer
    nmers = sliding_window(region, window=9)
    scored = score_epitopes(nmers, hla=hla)

    # Garder top N pour LLM (Claude tranche)
    top_candidates = scored[: max(top_n, 5)]

    mhc_status = mhc_available()
    epitopes_for_llm = [
        {
            "index": i,
            "sequence": e["peptide"],
            "ic50_nm": e.get("ic50_nm"),
            "qualitative_score": e["qualitative_score"],
            "method": e["method"],
            "source_position_in_protein": [
                region_offset + region.find(e["peptide"]),
                region_offset + region.find(e["peptide"]) + 9,
            ]
            if region.find(e["peptide"]) != -1
            else [-1, -1],
        }
        for i, e in enumerate(top_candidates)
    ]

    user_msg = (
        f"Cible : {target.name} (UniProt {target.uniprot_id}, longueur {len(protein)} aa)\n"
        f"HLA testé : {hla}\n"
        f"MHC predictor status : {json.dumps(mhc_status)}\n\n"
        f"Top {len(top_candidates)} candidats 9-mers scorés :\n"
        f"```json\n{json.dumps(epitopes_for_llm, indent=2)}\n```\n\n"
        "Sélectionne 3 à 8 épitopes (indices) à inclure dans le polyépitope, "
        "choisis le linker, et retourne le JSON conforme."
    )

    sys_prompt = load_prompt("antigen_designer")
    result = await call_agent(
        system_prompt=sys_prompt,
        user_message=user_msg,
        json_schema=_OUTPUT_SCHEMA,
        effort="medium",
        max_tokens=4000,
    )

    output_data = result.get("json") or {
        "selected_epitope_indices": list(range(min(5, len(top_candidates)))),
        "linker_strategy": "AAY",
        "rationale": "Fallback : sélection top 5 par défaut.",
        "warnings": result.get("warnings", []),
        "limitations_acknowledged": [],
    }

    selected_idx = output_data.get("selected_epitope_indices", [])
    selected_idx = [i for i in selected_idx if 0 <= i < len(top_candidates)]
    if not selected_idx:
        selected_idx = list(range(min(3, len(top_candidates))))

    epitopes = []
    for i in selected_idx:
        c = top_candidates[i]
        pos_in_region = region.find(c["peptide"])
        abs_pos = region_offset + pos_in_region if pos_in_region != -1 else -1
        epitopes.append(
            Epitope(
                sequence=c["peptide"],
                ic50_nm=c.get("ic50_nm"),
                qualitative_score=c["qualitative_score"],
                method=c["method"],
                hla=hla,
                source_position=[abs_pos, abs_pos + 9] if abs_pos >= 0 else [],
            )
        )

    linker = output_data.get("linker_strategy", "AAY")
    if linker == "AAY":
        polyepitope = "AAY".join(e.sequence for e in epitopes)
    elif linker == "GS":
        polyepitope = "GGGGS".join(e.sequence for e in epitopes)
    else:
        polyepitope = "".join(e.sequence for e in epitopes)

    return AntigenDesignerOutput(
        epitopes=epitopes,
        polyepitope_protein=polyepitope,
        linker_strategy=linker,
        warnings=list(output_data.get("warnings", [])),
        limitations_acknowledged=list(
            output_data.get("limitations_acknowledged", [])
        ),
    )
