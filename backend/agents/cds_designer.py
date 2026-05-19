"""Agent de design CDS — codon optimization pour expression humaine.

Pipeline :
1. reverse_translate déterministe (codon le plus fréquent par aa)
2. analyse CAI, GC, sites de restriction, motifs problématiques
3. LLM Claude pour résumer les issues et trancher si itération nécessaire
"""

from __future__ import annotations

from typing import Any

from backend.models.schemas import (
    CdsDesignerOutput,
    CdsVariant,
    DesignConstraints,
)
from backend.tools.codon_tables import (
    compute_cai,
    compute_gc_content,
    reverse_translate,
)
from backend.tools.restriction_sites import (
    scan_motifs_to_avoid,
    scan_restriction_sites,
)


def _audit_cds(cds: str, constraints: DesignConstraints) -> CdsVariant:
    """Audit déterministe d'une CDS."""
    cai = compute_cai(cds)
    gc_global = compute_gc_content(cds)
    gc_windows = compute_gc_content(cds, window=30)

    gc_extremes = []
    if isinstance(gc_windows, list):
        for i, gc in enumerate(gc_windows):
            if gc < 0.30:
                gc_extremes.append(
                    {
                        "position": i,
                        "window_gc": round(gc, 3),
                        "issue": "GC trop bas (<30%)",
                    }
                )
            elif gc > 0.80:
                gc_extremes.append(
                    {
                        "position": i,
                        "window_gc": round(gc, 3),
                        "issue": "GC trop élevé (>80%)",
                    }
                )

    restriction_hits = scan_restriction_sites(
        cds, enzymes=constraints.avoid_restriction_sites
    )
    motif_hits = scan_motifs_to_avoid(cds)

    issues = []
    if cai < 0.8:
        issues.append(f"CAI = {round(cai, 3)} < 0.8 (codon usage sous-optimal)")
    if not (constraints.gc_content_target[0] <= gc_global <= constraints.gc_content_target[1]):
        issues.append(
            f"%GC global {round(gc_global*100, 1)}% hors cible "
            f"[{int(constraints.gc_content_target[0]*100)}-{int(constraints.gc_content_target[1]*100)}%]"
        )
    if gc_extremes:
        issues.append(f"{len(gc_extremes)} fenêtres GC aberrantes")
    if restriction_hits:
        names = sorted({h["enzyme"] for h in restriction_hits})
        issues.append(
            f"{len(restriction_hits)} sites de restriction à éviter trouvés : {', '.join(names)}"
        )
    if motif_hits:
        issues.append(f"{len(motif_hits)} motifs problématiques détectés")
    if len(cds) > constraints.max_cds_length:
        issues.append(
            f"CDS {len(cds)} nt > max {constraints.max_cds_length}"
        )

    return CdsVariant(
        cds_sequence=cds,
        cai=round(cai, 3),
        gc_content_global=round(gc_global, 3),
        gc_extremes=gc_extremes,
        restriction_sites_found=restriction_hits,
        motifs_to_avoid_found=motif_hits,
        issues=issues,
    )


async def run_cds_designer(
    protein_sequence: str,
    constraints: DesignConstraints,
    n_variants: int = 1,
) -> CdsDesignerOutput:
    """Génère N variants de CDS optimisés (pour le MVP : variante unique déterministe)."""

    if not protein_sequence:
        return CdsDesignerOutput(variants=[])

    # Variante 1 : codon le plus fréquent (déterministe)
    cds_main = reverse_translate(protein_sequence, strategy="best")
    variants = [_audit_cds(cds_main, constraints)]

    # Pour n_variants > 1 : variantes simples (alternance codon 1er/2e plus fréquent)
    # Implémentation MVP minimaliste — pas de swap intelligent.
    if n_variants > 1:
        from backend.tools.codon_tables import HUMAN_CODON_USAGE, CODON_TO_AA

        cds_alt_chars: list[str] = []
        for i in range(0, len(cds_main), 3):
            codon = cds_main[i : i + 3]
            aa = CODON_TO_AA.get(codon, "?")
            alts = sorted(
                HUMAN_CODON_USAGE.get(aa, {codon: 1.0}).items(),
                key=lambda kv: -kv[1],
            )
            cds_alt_chars.append(alts[1][0] if len(alts) > 1 else codon)
        cds_alt = "".join(cds_alt_chars)
        variants.append(_audit_cds(cds_alt, constraints))

    return CdsDesignerOutput(variants=variants[:n_variants])
