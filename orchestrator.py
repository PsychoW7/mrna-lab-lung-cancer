"""
mRNA Lab — Orchestrateur principal.
Squelette à compléter. Lance les 6 sous-agents en chaîne avec tool-use Claude.

Lancement local : python orchestrator.py --strategy shared_TAA --mode quick
"""
from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
from typing import Any

from anthropic import AsyncAnthropic

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
PROMPTS_DIR = Path(__file__).parent / "prompts"

client = AsyncAnthropic()


# --------------------------------------------------------------------------
# Définition des outils exposés à Claude
# --------------------------------------------------------------------------
TOOLS: list[dict[str, Any]] = [
    {
        "name": "ncbi_gene_search",
        "description": "Recherche un gène humain via NCBI E-utilities. Retourne accession + résumé.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "uniprot_lookup",
        "description": "Récupère la séquence protéique canonique depuis UniProt.",
        "input_schema": {
            "type": "object",
            "properties": {"uniprot_id": {"type": "string"}},
            "required": ["uniprot_id"],
        },
    },
    {
        "name": "mhcflurry_predict",
        "description": "Prédit l'affinité IC50 (nM) d'un peptide pour un allèle HLA-I via MHCflurry local.",
        "input_schema": {
            "type": "object",
            "properties": {
                "peptide": {"type": "string", "minLength": 8, "maxLength": 12},
                "hla": {"type": "string"},
            },
            "required": ["peptide", "hla"],
        },
    },
    {
        "name": "rnafold_compute",
        "description": "Calcule la structure secondaire MFE d'une séquence ARN via ViennaRNA.",
        "input_schema": {
            "type": "object",
            "properties": {"rna_sequence": {"type": "string"}},
            "required": ["rna_sequence"],
        },
    },
    {
        "name": "compute_cai",
        "description": "Codon Adaptation Index pour expression humaine.",
        "input_schema": {
            "type": "object",
            "properties": {"cds": {"type": "string"}},
            "required": ["cds"],
        },
    },
    # ... ajouter les autres outils selon SPEC_AND_PROMPTS.md
]


# --------------------------------------------------------------------------
# Dispatch des appels d'outils — chaque entrée à implémenter dans tools/
# --------------------------------------------------------------------------
async def execute_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "ncbi_gene_search":
        from tools.ncbi import gene_search
        return await gene_search(**args)
    if name == "uniprot_lookup":
        from tools.uniprot import lookup
        return await lookup(**args)
    if name == "mhcflurry_predict":
        from tools.immuno import predict_ic50
        return await predict_ic50(**args)
    if name == "rnafold_compute":
        from tools.viennarna_wrapper import fold
        return fold(**args)
    if name == "compute_cai":
        from tools.codon_tables import cai
        return {"cai": cai(args["cds"], organism="human")}
    return {"error": f"Outil inconnu: {name}"}


# --------------------------------------------------------------------------
# Boucle agent générique
# --------------------------------------------------------------------------
async def run_agent(
    agent_name: str,
    user_input: dict[str, Any],
    max_iterations: int = 12,
) -> dict[str, Any]:
    """Boucle tool-use jusqu'à ce que l'agent retourne sa sortie finale."""
    system = (PROMPTS_DIR / f"{agent_name}.md").read_text()
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": json.dumps(user_input, ensure_ascii=False)}
    ]

    for i in range(max_iterations):
        resp = await client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=system,
            tools=TOOLS,
            messages=messages,
        )

        # Collecte des blocs
        if resp.stop_reason == "end_turn":
            text_blocks = [b.text for b in resp.content if b.type == "text"]
            full_text = "\n".join(text_blocks)
            # On suppose que l'agent termine par un JSON valide
            return _extract_final_json(full_text)

        if resp.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": resp.content})
            tool_results = []
            for block in resp.content:
                if block.type == "tool_use":
                    result = await execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False),
                    })
            messages.append({"role": "user", "content": tool_results})
            continue

        raise RuntimeError(f"Stop reason inattendu: {resp.stop_reason}")

    raise RuntimeError(f"Agent {agent_name} : limite d'itérations atteinte")


def _extract_final_json(text: str) -> dict[str, Any]:
    # Cherche le dernier bloc JSON dans la réponse
    import re
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if matches:
        return json.loads(matches[-1])
    # Fallback : tenter de parser tout le texte
    return {"raw_text": text, "warning": "Pas de JSON structuré détecté"}


# --------------------------------------------------------------------------
# Pipeline complet
# --------------------------------------------------------------------------
async def run_pipeline(user_request: dict[str, Any]) -> dict[str, Any]:
    print("⚠️  SIMULATION ÉDUCATIVE — ne pas utiliser cliniquement\n")

    results: dict[str, Any] = {"input": user_request}

    print("→ [1/6] Target Selector...")
    results["target"] = await run_agent("target_selector", user_request)

    if user_request["strategy"] != "tumor_suppressor_replacement":
        print("→ [2/6] Antigen Designer...")
        results["antigens"] = await run_agent("antigen_designer", {
            **user_request,
            "target": results["target"],
        })
        protein_to_encode = results["antigens"]["polyepitope_protein"]
    else:
        protein_to_encode = results["target"]["targets"][0]["protein_sequence"]

    print("→ [3/6] CDS Designer...")
    results["cds"] = await run_agent("cds_designer", {
        "protein_sequence": protein_to_encode,
        "constraints": user_request.get("design_constraints", {}),
    })

    print("→ [4/6] UTR Designer...")
    results["utr"] = await run_agent("utr_designer", {
        "cds_variants": results["cds"]["variants"],
        "uridine_modification": user_request.get("design_constraints", {}).get("uridine_modification", "m1Psi"),
    })

    print("→ [5/6] Structural Analyst...")
    results["structure"] = await run_agent("structural_analyst", {
        "constructs": [c["full_construct"] for c in results["utr"]["candidates"]],
    })

    if user_request.get("run_mode") == "deep":
        print("→ [6/6] Critic...")
        results["critique"] = await run_agent("critic", results)

    return results


# --------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--strategy", default="shared_TAA")
    p.add_argument("--mode", default="quick", choices=["quick", "deep"])
    args = p.parse_args()

    request = {
        "strategy": args.strategy,
        "patient_profile": {
            "cancer_subtype": "NSCLC_adenocarcinoma",
            "hla_type": "HLA-A*02:01",
        },
        "design_constraints": {"uridine_modification": "m1Psi"},
        "run_mode": args.mode,
        "n_candidates": 3,
    }

    out = asyncio.run(run_pipeline(request))
    Path("output.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print("\n✓ Résultats écrits dans output.json")
