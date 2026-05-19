"""Wrapper minimal pour NCBI E-utilities (Gene, Protein, Nucleotide).

Politesse: NCBI demande un email + max 3 req/s sans API key, 10 req/s avec.
Variables d'environnement:
  NCBI_EMAIL (obligatoire)
  NCBI_API_KEY (optionnelle, augmente le quota)
"""

from __future__ import annotations

import asyncio
import os
import xml.etree.ElementTree as ET
from typing import Any

import httpx

_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_RATE_LIMIT_DELAY = float(os.getenv("NCBI_RATE_LIMIT_DELAY", "0.4"))
_TIMEOUT = httpx.Timeout(30.0, connect=10.0)


def _common_params() -> dict[str, str]:
    email = os.getenv("NCBI_EMAIL", "mrna-lab@example.com")
    params: dict[str, str] = {"email": email, "tool": "mrna-lab"}
    api_key = os.getenv("NCBI_API_KEY")
    if api_key:
        params["api_key"] = api_key
    return params


async def ncbi_gene_search(query: str, retmax: int = 5) -> dict[str, Any]:
    """Recherche dans Entrez Gene (Homo sapiens par défaut)."""
    if "[Organism]" not in query:
        query = f'{query} AND "Homo sapiens"[Organism]'
    params = _common_params() | {
        "db": "gene",
        "term": query,
        "retmax": str(retmax),
        "retmode": "json",
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        await asyncio.sleep(_RATE_LIMIT_DELAY)
        r = await client.get(f"{_BASE}/esearch.fcgi", params=params)
        r.raise_for_status()
        data = r.json()
    ids = data.get("esearchresult", {}).get("idlist", [])
    return {
        "query": query,
        "count": int(data.get("esearchresult", {}).get("count", 0)),
        "gene_ids": ids,
    }


async def ncbi_fetch_nucleotide(accession: str) -> dict[str, Any]:
    """Récupère une séquence nucléotidique au format GenBank simple."""
    # 1) ESEARCH -> UID
    params_search = _common_params() | {
        "db": "nuccore",
        "term": accession,
        "retmode": "json",
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        await asyncio.sleep(_RATE_LIMIT_DELAY)
        r1 = await client.get(f"{_BASE}/esearch.fcgi", params=params_search)
        r1.raise_for_status()
        ids = r1.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return {"accession": accession, "error": "not_found"}
        uid = ids[0]

        # 2) EFETCH FASTA
        params_fetch = _common_params() | {
            "db": "nuccore",
            "id": uid,
            "rettype": "fasta",
            "retmode": "text",
        }
        await asyncio.sleep(_RATE_LIMIT_DELAY)
        r2 = await client.get(f"{_BASE}/efetch.fcgi", params=params_fetch)
        r2.raise_for_status()
        fasta = r2.text

    lines = fasta.strip().split("\n")
    header = lines[0] if lines else ""
    sequence = "".join(lines[1:]).upper()
    return {
        "accession": accession,
        "uid": uid,
        "header": header,
        "sequence": sequence,
        "length": len(sequence),
    }


async def ncbi_fetch_protein(accession: str) -> dict[str, Any]:
    """Récupère une séquence protéique."""
    params_search = _common_params() | {
        "db": "protein",
        "term": accession,
        "retmode": "json",
    }
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        await asyncio.sleep(_RATE_LIMIT_DELAY)
        r1 = await client.get(f"{_BASE}/esearch.fcgi", params=params_search)
        r1.raise_for_status()
        ids = r1.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return {"accession": accession, "error": "not_found"}
        uid = ids[0]

        params_fetch = _common_params() | {
            "db": "protein",
            "id": uid,
            "rettype": "fasta",
            "retmode": "text",
        }
        await asyncio.sleep(_RATE_LIMIT_DELAY)
        r2 = await client.get(f"{_BASE}/efetch.fcgi", params=params_fetch)
        r2.raise_for_status()
        fasta = r2.text

    lines = fasta.strip().split("\n")
    header = lines[0] if lines else ""
    sequence = "".join(lines[1:]).upper()
    return {
        "accession": accession,
        "uid": uid,
        "header": header,
        "sequence": sequence,
        "length": len(sequence),
    }
