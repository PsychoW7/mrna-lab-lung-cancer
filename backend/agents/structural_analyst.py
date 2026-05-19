"""Agent d'analyse structurale (ViennaRNA).

Purement déterministe. Si ViennaRNA n'est pas installé, retourne
explicitement un statut "indisponible" avec message clair.
"""

from __future__ import annotations

from backend.models.schemas import StructuralAnalystOutput, UtrDesignerOutput
from backend.tools.reference_data import HBB_5UTR, KOZAK_OPTIMAL
from backend.tools.viennarna_wrapper import (
    analyze_5utr_region,
    rnafold,
    viennarna_available,
)


def _detect_hotspots(
    dot_bracket: str, start_window: int = 50, depth_threshold: int = 15
) -> list[dict]:
    """Détecte hairpins profonds dans la fenêtre critique (5'UTR + début CDS).

    Heuristique simple : run continu de '(' suivi de '.' puis ')'.
    """
    hotspots = []
    if not dot_bracket:
        return hotspots
    window = dot_bracket[: start_window + 30]
    depth = 0
    for i, ch in enumerate(window):
        if ch == "(":
            depth += 1
            if depth >= depth_threshold:
                hotspots.append(
                    {
                        "position": i,
                        "depth": depth,
                        "issue": f"Hairpin profond (depth={depth}) dans zone critique",
                    }
                )
                depth = 0  # évite doublons
        elif ch == ")":
            depth = max(0, depth - 1)
    return hotspots


async def run_structural_analyst(
    construct: UtrDesignerOutput,
) -> StructuralAnalystOutput:
    if not construct.full_construct_rna:
        return StructuralAnalystOutput(
            viennarna_available=False,
            method=None,
            warnings=["Construct vide reçu par structural_analyst"],
        )

    status = viennarna_available()
    if not any(status.values()):
        return StructuralAnalystOutput(
            viennarna_available=False,
            method=None,
            global_length=len(construct.full_construct_rna),
            warnings=[
                "ViennaRNA non installé (ni binding Python `RNA`, ni binaire `RNAfold`).",
                "Installation : `pip install ViennaRNA` ou paquet système `viennarna`.",
                "Aucune valeur MFE n'est inventée — analyse structurale indisponible.",
            ],
        )

    # Repliement global
    full_fold = rnafold(construct.full_construct_rna)
    if not full_fold["available"]:
        return StructuralAnalystOutput(
            viennarna_available=False,
            method=full_fold.get("method"),
            global_length=len(construct.full_construct_rna),
            warnings=[full_fold.get("error", "Échec RNAfold")] + full_fold.get("warnings", []),
        )

    # Repliement local 5'UTR
    utr_length = len(HBB_5UTR) + len(KOZAK_OPTIMAL)
    region_fold = analyze_5utr_region(construct.full_construct_rna, utr_length=utr_length)

    hotspots = _detect_hotspots(full_fold["dot_bracket"], start_window=utr_length)

    return StructuralAnalystOutput(
        viennarna_available=True,
        method=full_fold.get("method"),
        global_mfe_kcal_mol=full_fold["mfe_kcal_mol"],
        global_dot_bracket=full_fold["dot_bracket"],
        global_length=len(construct.full_construct_rna),
        kozak_accessibility=region_fold.get("kozak_accessibility"),
        hotspots_unstable=hotspots,
        warnings=full_fold.get("warnings", []),
    )
