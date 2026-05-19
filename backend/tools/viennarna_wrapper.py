"""Wrapper ViennaRNA pour repliement secondaire d'ARN.

Tente d'importer le binding Python `RNA` (ViennaRNA). Si indisponible,
tente l'appel subprocess vers le binaire `RNAfold`. Si rien n'est dispo,
retourne explicitement un échec — PAS de simulation factice.
"""

from __future__ import annotations

import shutil
import subprocess
from typing import Any

# Tentative d'import du binding Python ViennaRNA
try:
    import RNA  # type: ignore

    _HAS_VIENNARNA_PYTHON = True
except ImportError:
    _HAS_VIENNARNA_PYTHON = False

_HAS_VIENNARNA_BIN = shutil.which("RNAfold") is not None


def viennarna_available() -> dict[str, bool]:
    return {
        "python_binding": _HAS_VIENNARNA_PYTHON,
        "rnafold_binary": _HAS_VIENNARNA_BIN,
    }


def rnafold(sequence: str) -> dict[str, Any]:
    """Replie une séquence ARN.

    Retour: {
      "available": bool,
      "method": "python_binding" | "subprocess" | None,
      "mfe_kcal_mol": float,
      "dot_bracket": str,
      "warnings": [...],
      "error": str (si available=False)
    }
    """
    seq = sequence.upper().replace("T", "U")
    warnings = []

    if not seq:
        return {
            "available": False,
            "method": None,
            "error": "Séquence vide",
            "warnings": [],
        }

    if len(seq) > 30000:
        warnings.append(
            f"Séquence longue ({len(seq)} nt), repliement potentiellement lent"
        )

    if _HAS_VIENNARNA_PYTHON:
        try:
            fc = RNA.fold_compound(seq)
            structure, mfe = fc.mfe()
            return {
                "available": True,
                "method": "python_binding",
                "mfe_kcal_mol": float(mfe),
                "dot_bracket": structure,
                "warnings": warnings
                + ["RNAfold ne modélise PAS les pseudo-knots ni les G-quadruplexes"],
            }
        except Exception as exc:
            return {
                "available": False,
                "method": "python_binding",
                "error": f"Échec ViennaRNA python: {exc}",
                "warnings": warnings,
            }

    if _HAS_VIENNARNA_BIN:
        try:
            result = subprocess.run(
                ["RNAfold", "--noPS"],
                input=seq,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode != 0:
                return {
                    "available": False,
                    "method": "subprocess",
                    "error": f"RNAfold failed: {result.stderr}",
                    "warnings": warnings,
                }
            # Sortie:
            # SEQ
            # ((....)) ( -5.20)
            lines = [ln for ln in result.stdout.strip().split("\n") if ln]
            if len(lines) < 2:
                return {
                    "available": False,
                    "method": "subprocess",
                    "error": "Sortie RNAfold inattendue",
                    "warnings": warnings,
                }
            # La dernière ligne contient structure + énergie
            last = lines[-1]
            # Format: "(((....))) ( -5.20)"
            parts = last.rsplit("(", 1)
            structure = parts[0].strip()
            mfe_str = parts[1].rstrip(")").strip()
            return {
                "available": True,
                "method": "subprocess",
                "mfe_kcal_mol": float(mfe_str),
                "dot_bracket": structure,
                "warnings": warnings
                + ["RNAfold ne modélise PAS les pseudo-knots ni les G-quadruplexes"],
            }
        except Exception as exc:
            return {
                "available": False,
                "method": "subprocess",
                "error": f"Échec RNAfold subprocess: {exc}",
                "warnings": warnings,
            }

    return {
        "available": False,
        "method": None,
        "error": (
            "ViennaRNA n'est pas installé. Installation: `pip install ViennaRNA` "
            "(binding Python) ou installer le paquet système `viennarna`."
        ),
        "warnings": warnings,
    }


def analyze_5utr_region(full_construct: str, utr_length: int = 50) -> dict[str, Any]:
    """Analyse spécifique de la région 5'UTR + début CDS (zone critique).

    Retourne MFE locale, accessibilité approximative de Kozak.
    """
    region = full_construct[: utr_length + 30]  # 5'UTR + premiers 30nt CDS
    fold = rnafold(region)
    if not fold["available"]:
        return {**fold, "region_length": len(region)}

    structure = fold["dot_bracket"]
    # Compte des appariements dans la région Kozak (approximation)
    # Kozak = positions utr_length-6 à utr_length+4 typiquement
    kozak_start = max(0, utr_length - 6)
    kozak_end = min(len(structure), utr_length + 4)
    kozak_region = structure[kozak_start:kozak_end]
    n_paired = sum(1 for c in kozak_region if c in "()")
    accessibility = (
        1.0 - (n_paired / len(kozak_region)) if kozak_region else 1.0
    )

    return {
        **fold,
        "region_length": len(region),
        "kozak_accessibility": round(accessibility, 3),
        "kozak_window": kozak_region,
    }
