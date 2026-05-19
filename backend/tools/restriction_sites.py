"""Sites de reconnaissance des principales endonucléases de restriction.

Sites en ADN (T, pas U). On convertit U->T avant scan.
"""

from __future__ import annotations

import re

# Subset des enzymes courantes en clonage moléculaire
RESTRICTION_SITES: dict[str, str] = {
    "EcoRI": "GAATTC",
    "BamHI": "GGATCC",
    "HindIII": "AAGCTT",
    "NotI": "GCGGCCGC",
    "XhoI": "CTCGAG",
    "SalI": "GTCGAC",
    "PstI": "CTGCAG",
    "SmaI": "CCCGGG",
    "KpnI": "GGTACC",
    "SacI": "GAGCTC",
    "XbaI": "TCTAGA",
    "NcoI": "CCATGG",
    "NdeI": "CATATG",
    "BglII": "AGATCT",
    "SpeI": "ACTAGT",
}


def scan_restriction_sites(
    sequence: str, enzymes: list[str] | None = None
) -> list[dict]:
    """Retourne les positions des sites de restriction trouvés.

    sequence: ADN ou ARN.
    enzymes: liste de noms (cf. RESTRICTION_SITES). None = toutes.

    Retour: [{"enzyme": "EcoRI", "site": "GAATTC", "position": 145}, ...]
    """
    seq = sequence.upper().replace("U", "T")
    enzymes = enzymes or list(RESTRICTION_SITES.keys())
    hits = []
    for enzyme in enzymes:
        if enzyme not in RESTRICTION_SITES:
            continue
        site = RESTRICTION_SITES[enzyme]
        for m in re.finditer(site, seq):
            hits.append(
                {"enzyme": enzyme, "site": site, "position": m.start()}
            )
    return sorted(hits, key=lambda h: h["position"])


# Motifs à éviter dans une CDS d'ARNm thérapeutique
PROBLEMATIC_MOTIFS: dict[str, str] = {
    "AU-rich (ARE)": "AUUUA",  # déstabilise l'ARNm
    "Kozak-like internal": "ACCAUGG",
    "TTTTT/UUUUU (poly-U)": "UUUUUU",
    "AAAAA (poly-A interne)": "AAAAAA",
    "CCCCC": "CCCCCC",
    "GGGGG (G-quadruplex potentiel)": "GGGGGG",
    "miRNA-122 seed (foie)": "ACACUCC",  # exemple, pour info
}


def scan_motifs_to_avoid(sequence: str) -> list[dict]:
    """Détecte les motifs problématiques pour l'expression."""
    seq = sequence.upper()
    hits = []
    for name, motif in PROBLEMATIC_MOTIFS.items():
        # On scanne en ARN (U)
        seq_rna = seq.replace("T", "U")
        for m in re.finditer(motif, seq_rna):
            hits.append({"motif": name, "sequence": motif, "position": m.start()})
    # Détection de runs >= 7 nt identiques
    for run in re.finditer(r"([ACGUT])\1{6,}", seq.replace("T", "U")):
        hits.append(
            {
                "motif": f"Run homopolymère ({run.group(1)})",
                "sequence": run.group(0),
                "position": run.start(),
            }
        )
    return sorted(hits, key=lambda h: h["position"])
