"""Agent de design UTR + cap + polyA.

Essentiellement déterministe :
- 5'UTR HBB de référence
- Kozak optimal GCCACC + AUG
- 3'UTR : HBA1 OU proxy AES/mtRNR1 (choix simple selon CDS length)
- polyA tail 120 A
"""

from __future__ import annotations

import re

from backend.models.schemas import CdsVariant, DesignConstraints, UtrDesignerOutput
from backend.tools.reference_data import (
    AES_MTRNR1_3UTR_PROXY,
    HBA1_3UTR,
    HBB_5UTR,
    KOZAK_OPTIMAL,
)


def _detect_uorfs(utr_5: str) -> list[dict]:
    """Détecte AUG en amont dans le 5'UTR (uORF potentiel)."""
    hits = []
    for m in re.finditer(r"AUG", utr_5.upper().replace("T", "U")):
        hits.append({"position": m.start(), "context": utr_5[max(0, m.start() - 3) : m.start() + 6]})
    return hits


async def run_utr_designer(
    cds_variant: CdsVariant,
    constraints: DesignConstraints,
    use_3utr: str = "HBA1",  # "HBA1" | "AES_mtRNR1_proxy"
) -> UtrDesignerOutput:
    cds = cds_variant.cds_sequence
    warnings: list[str] = []

    if not cds:
        return UtrDesignerOutput(
            full_construct_rna="",
            components={},
            modifications=[],
            total_length_nt=0,
            warnings=["CDS vide reçue par utr_designer"],
        )

    cds = cds.upper().replace("T", "U")
    if not cds.startswith("AUG"):
        warnings.append(
            f"CDS ne commence pas par AUG (commence par '{cds[:3]}') — Kozak risque d'être inefficace"
        )

    # Détection uORFs
    uorfs = _detect_uorfs(HBB_5UTR)
    if uorfs:
        warnings.append(
            f"{len(uorfs)} AUG en amont dans 5'UTR HBB de référence — uORF possible(s) : {uorfs}"
        )

    # 3'UTR choisi
    if use_3utr == "AES_mtRNR1_proxy":
        utr3 = AES_MTRNR1_3UTR_PROXY
        utr3_source = "Proxy AES+mtRNR1 (style Moderna mRNA-1273, séquence éducative)"
    else:
        utr3 = HBA1_3UTR
        utr3_source = "HBA1 NM_000558.5 (α-globine humaine)"

    polyA_len = 120
    polyA = "A" * polyA_len

    full_construct = HBB_5UTR + KOZAK_OPTIMAL + cds + utr3 + polyA

    modifications = []
    if constraints.uridine_modification in ("pseudoU", "m1Psi"):
        modifications.append(
            f"All U replaced by {constraints.uridine_modification} (modified nucleoside)"
        )

    components = {
        "cap": "m7G-cap1 (specified, not represented in sequence)",
        "5utr": HBB_5UTR,
        "5utr_source": "HBB NM_000518.5 (positions 1-50)",
        "kozak": KOZAK_OPTIMAL,
        "cds": cds,
        "3utr": utr3,
        "3utr_source": utr3_source,
        "polyA": f"A({polyA_len})",
    }

    return UtrDesignerOutput(
        full_construct_rna=full_construct,
        components=components,
        modifications=modifications,
        total_length_nt=len(full_construct),
        warnings=warnings,
    )
