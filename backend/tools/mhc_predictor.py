"""Prédiction d'affinité MHC-I.

Tente MHCflurry si disponible. Sinon retourne une matrice de scoring
naïve (PSSM-like simplifiée) avec un avertissement explicite — PAS de
valeurs IC50 inventées.
"""

from __future__ import annotations

from typing import Any

try:
    from mhcflurry import Class1PresentationPredictor  # type: ignore

    _PREDICTOR = Class1PresentationPredictor.load()
    _HAS_MHCFLURRY = True
except Exception:
    _PREDICTOR = None
    _HAS_MHCFLURRY = False


# Préférences résidus pour HLA-A*02:01 — ancres positions 2 (L,M,I) et 9 (V,L,I)
# Source: Falk 1991, Rammensee 1995
_A0201_PREF_P2 = {"L": 1.0, "M": 0.9, "I": 0.8, "V": 0.5, "A": 0.4, "T": 0.4}
_A0201_PREF_P9 = {"V": 1.0, "L": 0.95, "I": 0.85, "A": 0.5}


def mhc_available() -> dict[str, bool | str]:
    return {
        "mhcflurry": _HAS_MHCFLURRY,
        "note": (
            "MHCflurry indisponible — utilisation d'un scoring matriciel naïf "
            "spécifique à HLA-A*02:01. Les valeurs ne sont PAS des IC50 réelles."
        )
        if not _HAS_MHCFLURRY
        else "MHCflurry actif",
    }


def sliding_window(protein_seq: str, window: int = 9) -> list[str]:
    """Génère tous les k-mers d'une protéine."""
    return [protein_seq[i : i + window] for i in range(len(protein_seq) - window + 1)]


def _naive_a0201_score(peptide: str) -> float:
    """Score qualitatif 0-1 pour binding HLA-A*02:01 (heuristique uniquement).

    Plus haut = meilleur. Basé sur ancres P2 et P9.
    """
    if len(peptide) != 9:
        return 0.0
    p2 = _A0201_PREF_P2.get(peptide[1], 0.1)
    p9 = _A0201_PREF_P9.get(peptide[8], 0.1)
    return round(p2 * p9, 3)


def mhcflurry_predict(peptide: str, hla: str = "HLA-A*02:01") -> dict[str, Any]:
    """Prédit l'affinité MHC-I d'un peptide.

    Retour: {"peptide": ..., "hla": ..., "ic50_nm": float | None,
             "method": "mhcflurry" | "naive_heuristic",
             "qualitative_score": float (0-1),
             "warning": str | None}
    """
    if _HAS_MHCFLURRY and _PREDICTOR is not None:
        try:
            df = _PREDICTOR.predict_to_dataframe(
                peptides=[peptide], alleles=[hla]
            )
            row = df.iloc[0]
            ic50 = float(row.get("affinity", 0.0))
            return {
                "peptide": peptide,
                "hla": hla,
                "ic50_nm": ic50,
                "method": "mhcflurry",
                "qualitative_score": round(
                    max(0.0, min(1.0, 1.0 - ic50 / 5000.0)), 3
                ),
                "warning": None,
            }
        except Exception as exc:
            return {
                "peptide": peptide,
                "hla": hla,
                "ic50_nm": None,
                "method": "mhcflurry_failed",
                "qualitative_score": 0.0,
                "warning": f"MHCflurry erreur: {exc}",
            }

    # Fallback naïf — HLA-A*02:01 uniquement
    if hla != "HLA-A*02:01":
        return {
            "peptide": peptide,
            "hla": hla,
            "ic50_nm": None,
            "method": "naive_heuristic",
            "qualitative_score": 0.0,
            "warning": (
                f"MHCflurry indispo et heuristique naïve calibrée pour "
                f"HLA-A*02:01 uniquement, pas pour {hla}. Score = 0."
            ),
        }
    return {
        "peptide": peptide,
        "hla": hla,
        "ic50_nm": None,
        "method": "naive_heuristic",
        "qualitative_score": _naive_a0201_score(peptide),
        "warning": (
            "Heuristique P2/P9 — score qualitatif uniquement, PAS d'IC50. "
            "Installer MHCflurry pour valeurs réelles."
        ),
    }


def score_epitopes(
    peptides: list[str], hla: str = "HLA-A*02:01"
) -> list[dict[str, Any]]:
    """Score une liste de peptides, trié décroissant."""
    scored = [mhcflurry_predict(p, hla) for p in peptides]
    return sorted(scored, key=lambda x: -x["qualitative_score"])
