"""Orchestrateur mRNA Lab.

Coordonne les 6 sous-agents selon la stratégie demandée.
Émet des événements via async generator pour streaming SSE côté frontend.

Format d'événement :
{
  "type": "agent_start" | "agent_done" | "agent_error" | "log" | "final",
  "agent": "target_selector",
  "timestamp": "...",
  "data": {...}
}
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from typing import Any, AsyncIterator

from backend.agents import (
    run_antigen_designer,
    run_cds_designer,
    run_critic,
    run_structural_analyst,
    run_target_selector,
    run_utr_designer,
)
from backend.llm import llm_status
from backend.models.schemas import (
    MRNACandidate,
    RunRequest,
    RunResult,
    Target,
)


def _event(event_type: str, agent: str | None = None, **data: Any) -> dict[str, Any]:
    return {
        "type": event_type,
        "agent": agent,
        "ts": time.time(),
        "data": data,
    }


def _resolve_strategy(request: RunRequest) -> str:
    """Décide la stratégie si 'auto'.

    Heuristique :
    - patient a des driver mutations actionables -> personalized_neoantigen
    - sinon -> shared_TAA
    """
    if request.strategy != "auto":
        return request.strategy
    if request.patient_profile.driver_mutations:
        return "personalized_neoantigen"
    return "shared_TAA"


async def run_pipeline(request: RunRequest) -> AsyncIterator[dict[str, Any]]:
    """Lance le pipeline complet et yield des events."""
    run_id = str(uuid.uuid4())
    strategy = _resolve_strategy(request)

    yield _event(
        "run_start",
        run_id=run_id,
        request=request.model_dump(by_alias=True),
        resolved_strategy=strategy,
        llm_status=llm_status(),
    )

    candidates: list[MRNACandidate] = []
    aggregated_warnings: list[str] = []
    reasoning_trace: list[str] = [
        f"Stratégie résolue : {strategy}",
        f"Profil patient : {request.patient_profile.cancer_subtype}, stage {request.patient_profile.stage}, HLA {request.patient_profile.hla_type}",
    ]

    # ---------- ÉTAPE 1 : Target Selector ----------
    yield _event("agent_start", agent="target_selector")
    try:
        ts_out = await run_target_selector(strategy, request.patient_profile)
        aggregated_warnings.extend(ts_out.warnings)
        reasoning_trace.append(
            f"Target selector : {len(ts_out.targets)} cible(s) sélectionnée(s) — "
            f"{[t.name for t in ts_out.targets]}"
        )
        yield _event(
            "agent_done",
            agent="target_selector",
            output=ts_out.model_dump(by_alias=True),
        )
    except Exception as exc:
        yield _event(
            "agent_error",
            agent="target_selector",
            error=str(exc),
        )
        return

    if not ts_out.targets:
        yield _event(
            "run_error",
            error="Aucune cible identifiée — pipeline arrêté.",
        )
        return

    # ---------- ÉTAPE 2 : Antigen Designer (sauf TP53 replacement) ----------
    for cand_idx, target in enumerate(ts_out.targets[: request.n_candidates]):
        candidate_id = f"cand_{cand_idx + 1:02d}"
        candidate_trace = list(reasoning_trace) + [
            f"Cible primaire candidat {candidate_id} : {target.name}"
        ]

        antigen_out = None
        if strategy != "tumor_suppressor_replacement":
            yield _event(
                "agent_start", agent="antigen_designer", candidate_id=candidate_id
            )
            try:
                # Position mutation si néoantigène
                mut_pos = None
                if strategy == "personalized_neoantigen":
                    # Recherche première mutation matching
                    from backend.tools.reference_data import (
                        NSCLC_DRIVER_MUTATIONS,
                    )

                    for mid in request.patient_profile.driver_mutations or []:
                        info = NSCLC_DRIVER_MUTATIONS.get(mid)
                        if info and info.get("uniprot_id") == target.uniprot_id:
                            mut_pos = info["position"]
                            break

                antigen_out = await run_antigen_designer(
                    target=target,
                    hla=request.patient_profile.hla_type,
                    mutation_position=mut_pos,
                )
                aggregated_warnings.extend(antigen_out.warnings)
                candidate_trace.append(
                    f"Antigen designer : {len(antigen_out.epitopes)} épitopes retenus, "
                    f"polyépitope {len(antigen_out.polyepitope_protein)} aa, linker {antigen_out.linker_strategy}"
                )
                yield _event(
                    "agent_done",
                    agent="antigen_designer",
                    candidate_id=candidate_id,
                    output=antigen_out.model_dump(by_alias=True),
                )
            except Exception as exc:
                yield _event(
                    "agent_error",
                    agent="antigen_designer",
                    candidate_id=candidate_id,
                    error=str(exc),
                )
                continue

        # ---------- ÉTAPE 3 : CDS Designer ----------
        # Protéine à encoder : polyépitope OU séquence cible (TP53 etc.)
        if antigen_out and antigen_out.polyepitope_protein:
            protein_to_encode = antigen_out.polyepitope_protein
            candidate_trace.append(
                f"CDS : encodera le polyépitope ({len(protein_to_encode)} aa)"
            )
        else:
            protein_to_encode = target.protein_sequence or ""
            candidate_trace.append(
                f"CDS : encodera la séquence cible complète ({len(protein_to_encode)} aa)"
            )

        yield _event("agent_start", agent="cds_designer", candidate_id=candidate_id)
        try:
            cds_out = await run_cds_designer(
                protein_sequence=protein_to_encode,
                constraints=request.design_constraints,
            )
            candidate_trace.append(
                f"CDS designer : {len(cds_out.variants)} variant(s) générés, "
                f"CAI primaire = {cds_out.variants[0].cai if cds_out.variants else 'N/A'}"
            )
            yield _event(
                "agent_done",
                agent="cds_designer",
                candidate_id=candidate_id,
                output=cds_out.model_dump(by_alias=True),
            )
        except Exception as exc:
            yield _event(
                "agent_error",
                agent="cds_designer",
                candidate_id=candidate_id,
                error=str(exc),
            )
            continue

        if not cds_out.variants:
            continue

        cds_primary = cds_out.variants[0]

        # ---------- ÉTAPE 4 : UTR Designer ----------
        yield _event("agent_start", agent="utr_designer", candidate_id=candidate_id)
        try:
            utr_out = await run_utr_designer(
                cds_variant=cds_primary,
                constraints=request.design_constraints,
            )
            aggregated_warnings.extend(utr_out.warnings)
            candidate_trace.append(
                f"UTR designer : construct {utr_out.total_length_nt} nt"
            )
            yield _event(
                "agent_done",
                agent="utr_designer",
                candidate_id=candidate_id,
                output=utr_out.model_dump(by_alias=True),
            )
        except Exception as exc:
            yield _event(
                "agent_error",
                agent="utr_designer",
                candidate_id=candidate_id,
                error=str(exc),
            )
            continue

        # ---------- ÉTAPE 5 : Structural Analyst ----------
        yield _event(
            "agent_start", agent="structural_analyst", candidate_id=candidate_id
        )
        try:
            struct_out = await run_structural_analyst(utr_out)
            aggregated_warnings.extend(struct_out.warnings)
            candidate_trace.append(
                f"Structural : ViennaRNA={'OK' if struct_out.viennarna_available else 'INDISPO'}, "
                f"MFE={struct_out.global_mfe_kcal_mol} kcal/mol, "
                f"Kozak access={struct_out.kozak_accessibility}"
            )
            yield _event(
                "agent_done",
                agent="structural_analyst",
                candidate_id=candidate_id,
                output=struct_out.model_dump(by_alias=True),
            )
        except Exception as exc:
            yield _event(
                "agent_error",
                agent="structural_analyst",
                candidate_id=candidate_id,
                error=str(exc),
            )
            struct_out = None

        # ---------- Assemblage du candidat ----------
        candidate = MRNACandidate(
            candidate_id=candidate_id,
            strategy=strategy,
            target=target,
            antigen=antigen_out,
            cds=cds_primary,
            construct=utr_out,
            structure=struct_out,
            reasoning_trace=candidate_trace,
        )
        candidates.append(candidate)
        yield _event(
            "candidate_ready",
            candidate_id=candidate_id,
            output=candidate.model_dump(by_alias=True),
        )

    # ---------- ÉTAPE 6 : Critic (mode deep uniquement) ----------
    critic_out = None
    if request.run_mode == "deep" and candidates:
        yield _event("agent_start", agent="critic")
        try:
            critic_out = await run_critic(candidates)
            # Reporter les composite scores sur les candidats
            ranking_map = {
                r.get("id"): r.get("composite_score")
                for r in critic_out.candidates_ranking
            }
            for c in candidates:
                if c.candidate_id in ranking_map:
                    c.composite_score = ranking_map[c.candidate_id]
            yield _event(
                "agent_done", agent="critic", output=critic_out.model_dump(by_alias=True)
            )
        except Exception as exc:
            yield _event("agent_error", agent="critic", error=str(exc))

    # ---------- Final ----------
    result = RunResult(
        run_id=run_id,
        request=request,
        candidates=candidates,
        critic=critic_out,
        warnings_aggregated=list(dict.fromkeys(aggregated_warnings)),  # dédoublonne
    )
    yield _event("final", output=result.model_dump(by_alias=True))
