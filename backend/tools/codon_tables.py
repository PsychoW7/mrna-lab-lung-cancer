"""Table d'usage des codons humains (Kazusa, Homo sapiens).

Source: Codon usage database (CUD), Kazusa, https://www.kazusa.or.jp/codon/
Taxon ID 9606 (Homo sapiens), agrégé tous tissus confondus.

NOTE: usage agrégé, pas tissu-spécifique. Le poumon a un biais légèrement
différent (notamment pour certains codons riches en CG).
"""

from __future__ import annotations

# Fréquence relative par codon SYNONYME, somme = 1.0 par acide aminé.
# Format: {aa: {codon: freq}} où codon est en ARN (U au lieu de T).
HUMAN_CODON_USAGE: dict[str, dict[str, float]] = {
    "F": {"UUU": 0.45, "UUC": 0.55},
    "L": {
        "UUA": 0.07,
        "UUG": 0.13,
        "CUU": 0.13,
        "CUC": 0.20,
        "CUA": 0.07,
        "CUG": 0.40,
    },
    "I": {"AUU": 0.36, "AUC": 0.48, "AUA": 0.16},
    "M": {"AUG": 1.0},
    "V": {"GUU": 0.18, "GUC": 0.24, "GUA": 0.11, "GUG": 0.47},
    "S": {
        "UCU": 0.18,
        "UCC": 0.22,
        "UCA": 0.15,
        "UCG": 0.06,
        "AGU": 0.15,
        "AGC": 0.24,
    },
    "P": {"CCU": 0.28, "CCC": 0.33, "CCA": 0.27, "CCG": 0.11},
    "T": {"ACU": 0.24, "ACC": 0.36, "ACA": 0.28, "ACG": 0.12},
    "A": {"GCU": 0.26, "GCC": 0.40, "GCA": 0.23, "GCG": 0.11},
    "Y": {"UAU": 0.43, "UAC": 0.57},
    "*": {"UAA": 0.28, "UAG": 0.20, "UGA": 0.52},
    "H": {"CAU": 0.41, "CAC": 0.59},
    "Q": {"CAA": 0.25, "CAG": 0.75},
    "N": {"AAU": 0.46, "AAC": 0.54},
    "K": {"AAA": 0.42, "AAG": 0.58},
    "D": {"GAU": 0.46, "GAC": 0.54},
    "E": {"GAA": 0.42, "GAG": 0.58},
    "C": {"UGU": 0.45, "UGC": 0.55},
    "W": {"UGG": 1.0},
    "R": {
        "CGU": 0.08,
        "CGC": 0.19,
        "CGA": 0.11,
        "CGG": 0.21,
        "AGA": 0.20,
        "AGG": 0.20,
    },
    "G": {"GGU": 0.16, "GGC": 0.34, "GGA": 0.25, "GGG": 0.25},
}

# Table inverse codon -> aa
CODON_TO_AA: dict[str, str] = {
    codon: aa for aa, codons in HUMAN_CODON_USAGE.items() for codon in codons
}

# Codon le plus fréquent par aa (utilisé en première passe)
BEST_CODON: dict[str, str] = {
    aa: max(codons, key=codons.get) for aa, codons in HUMAN_CODON_USAGE.items()
}

# Tableau IUPAC des acides aminés en code 1-lettre
AA_1LETTER = set("ACDEFGHIKLMNPQRSTVWY*")


def translate(cds: str) -> str:
    """Traduit une CDS ARN en séquence protéique (code 1-lettre)."""
    cds = cds.upper().replace("T", "U")
    if len(cds) % 3 != 0:
        raise ValueError(f"Longueur CDS non multiple de 3: {len(cds)}")
    aa_seq = []
    for i in range(0, len(cds), 3):
        codon = cds[i : i + 3]
        if codon not in CODON_TO_AA:
            raise ValueError(f"Codon inconnu '{codon}' en position {i}")
        aa_seq.append(CODON_TO_AA[codon])
    return "".join(aa_seq)


def reverse_translate(protein: str, strategy: str = "best") -> str:
    """Convertit une séquence protéique en CDS ARN.

    strategy='best' utilise le codon le plus fréquent.
    Ajoute STOP (UAA) si absent.
    """
    protein = protein.upper()
    cds_parts = []
    for aa in protein:
        if aa not in AA_1LETTER:
            raise ValueError(f"Acide aminé inconnu: '{aa}'")
        cds_parts.append(BEST_CODON[aa])
    cds = "".join(cds_parts)
    # Ajoute stop si absent
    if not protein.endswith("*"):
        cds += BEST_CODON["*"]
    return cds


def compute_cai(cds: str) -> float:
    """Calcule le Codon Adaptation Index.

    CAI = exp(mean(log(w_i))) où w_i = freq(codon_i) / freq(best_codon_aa_i).
    """
    import math

    cds = cds.upper().replace("T", "U")
    if len(cds) % 3 != 0:
        raise ValueError(f"CDS longueur non multiple de 3: {len(cds)}")

    log_w_sum = 0.0
    n = 0
    for i in range(0, len(cds), 3):
        codon = cds[i : i + 3]
        if codon not in CODON_TO_AA:
            continue
        aa = CODON_TO_AA[codon]
        if aa in ("M", "W", "*"):
            continue  # un seul codon, n'apporte pas d'info
        max_freq = max(HUMAN_CODON_USAGE[aa].values())
        w = HUMAN_CODON_USAGE[aa][codon] / max_freq
        if w <= 0:
            w = 0.01
        log_w_sum += math.log(w)
        n += 1
    if n == 0:
        return 0.0
    return math.exp(log_w_sum / n)


def compute_gc_content(sequence: str, window: int | None = None) -> float | list[float]:
    """Retourne le %GC global, ou la liste de %GC par fenêtre glissante.

    window=None -> float global. window=N -> list[float] par fenêtre de N nt.
    """
    sequence = sequence.upper().replace("U", "T")
    if window is None:
        if not sequence:
            return 0.0
        gc = sum(1 for b in sequence if b in "GC")
        return gc / len(sequence)
    # fenêtre glissante
    out = []
    for i in range(0, len(sequence) - window + 1):
        sub = sequence[i : i + window]
        gc = sum(1 for b in sub if b in "GC")
        out.append(gc / window)
    return out
