"""Wrapper UniProt REST API."""

from __future__ import annotations

from typing import Any

import httpx

_BASE = "https://rest.uniprot.org/uniprotkb"
_TIMEOUT = httpx.Timeout(30.0, connect=10.0)


async def uniprot_lookup(uniprot_id: str) -> dict[str, Any]:
    """Récupère les infos UniProt + séquence canonique."""
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        r = await client.get(f"{_BASE}/{uniprot_id}.json")
        if r.status_code == 404:
            return {"uniprot_id": uniprot_id, "error": "not_found"}
        r.raise_for_status()
        data = r.json()

    seq_block = data.get("sequence", {})
    protein_desc = data.get("proteinDescription", {})
    rec_name = protein_desc.get("recommendedName", {})
    full_name = rec_name.get("fullName", {}).get("value", "")
    organism = data.get("organism", {}).get("scientificName", "")

    return {
        "uniprot_id": uniprot_id,
        "protein_name": full_name,
        "organism": organism,
        "sequence": seq_block.get("value", ""),
        "length": seq_block.get("length", 0),
        "molecular_weight": seq_block.get("molWeight", 0),
        "gene_names": [g.get("geneName", {}).get("value", "") for g in data.get("genes", [])],
    }


async def uniprot_search(query: str, size: int = 5) -> dict[str, Any]:
    """Recherche libre dans UniProt."""
    params = {
        "query": query,
        "format": "json",
        "size": str(size),
        "fields": "accession,id,protein_name,organism_name,length",
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        r = await client.get(f"{_BASE}/search", params=params)
        r.raise_for_status()
        data = r.json()
    results = data.get("results", [])
    return {
        "query": query,
        "count": len(results),
        "results": [
            {
                "uniprot_id": e.get("primaryAccession", ""),
                "name": e.get("proteinDescription", {})
                .get("recommendedName", {})
                .get("fullName", {})
                .get("value", ""),
                "organism": e.get("organism", {}).get("scientificName", ""),
                "length": e.get("sequence", {}).get("length", 0),
            }
            for e in results
        ],
    }
