"""Pydantic models pour l'API et les échanges inter-agents."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

# ============================================================
# Inputs
# ============================================================


class PatientProfile(BaseModel):
    cancer_subtype: Literal[
        "NSCLC_adenocarcinoma", "NSCLC_squamous", "SCLC"
    ] = "NSCLC_adenocarcinoma"
    stage: Literal["I", "II", "III", "IV"] = "III"
    driver_mutations: list[str] = Field(default_factory=list)
    hla_type: str = "HLA-A*02:01"
    tmb: float | None = None


class DesignConstraints(BaseModel):
    max_cds_length: int = 2400
    gc_content_target: tuple[float, float] = (0.50, 0.65)
    avoid_restriction_sites: list[str] = Field(
        default_factory=lambda: ["EcoRI", "BamHI"]
    )
    uridine_modification: Literal["pseudoU", "m1Psi", "none"] = "m1Psi"


class RunRequest(BaseModel):
    strategy: Literal[
        "personalized_neoantigen",
        "shared_TAA",
        "tumor_suppressor_replacement",
        "auto",
    ] = "auto"
    patient_profile: PatientProfile = Field(default_factory=PatientProfile)
    design_constraints: DesignConstraints = Field(default_factory=DesignConstraints)
    run_mode: Literal["quick", "deep"] = "quick"
    n_candidates: int = 1


# ============================================================
# Agent outputs
# ============================================================


class Target(BaseModel):
    name: str
    uniprot_id: str | None = None
    rationale: str
    literature_refs: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    protein_sequence: str | None = None


class TargetSelectorOutput(BaseModel):
    targets: list[Target] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class Epitope(BaseModel):
    sequence: str
    ic50_nm: float | None = None
    qualitative_score: float = 0.0
    method: str = "unknown"
    hla: str = "HLA-A*02:01"
    source_position: list[int] = Field(default_factory=list)


class AntigenDesignerOutput(BaseModel):
    epitopes: list[Epitope] = Field(default_factory=list)
    polyepitope_protein: str = ""
    linker_strategy: str = "AAY"
    warnings: list[str] = Field(default_factory=list)
    limitations_acknowledged: list[str] = Field(default_factory=list)


class CdsVariant(BaseModel):
    cds_sequence: str
    cai: float = 0.0
    gc_content_global: float = 0.0
    gc_extremes: list[dict[str, Any]] = Field(default_factory=list)
    restriction_sites_found: list[dict[str, Any]] = Field(default_factory=list)
    motifs_to_avoid_found: list[dict[str, Any]] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class CdsDesignerOutput(BaseModel):
    variants: list[CdsVariant] = Field(default_factory=list)


class UtrComponents(BaseModel):
    cap: str = "m7G-cap1"
    five_utr: str = Field(alias="5utr")
    five_utr_source: str = Field(alias="5utr_source")
    kozak: str = "GCCACC"
    cds: str
    three_utr: str = Field(alias="3utr")
    three_utr_source: str = Field(alias="3utr_source")
    polyA: str

    model_config = {"populate_by_name": True}


class UtrDesignerOutput(BaseModel):
    full_construct_rna: str
    components: dict[str, Any]
    modifications: list[str] = Field(default_factory=list)
    total_length_nt: int = 0
    warnings: list[str] = Field(default_factory=list)


class StructuralAnalystOutput(BaseModel):
    viennarna_available: bool = False
    method: str | None = None
    global_mfe_kcal_mol: float | None = None
    global_dot_bracket: str | None = None
    global_length: int = 0
    kozak_accessibility: float | None = None
    hotspots_unstable: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class CandidateCritique(BaseModel):
    id: str
    strengths: list[str]
    weaknesses: list[str]
    blind_spots: list[str]
    would_a_pi_approve: str


class CriticOutput(BaseModel):
    candidates_ranking: list[dict[str, Any]] = Field(default_factory=list)
    per_candidate_critique: list[CandidateCritique] = Field(default_factory=list)
    overall_disclaimer: str = ""


# ============================================================
# Final candidate
# ============================================================


class MRNACandidate(BaseModel):
    # `mrna_construct` côté Python (évite le shadow de `BaseModel.construct` legacy).
    # Sérialisé comme `construct` côté JSON via l'alias pour rester cohérent avec
    # le frontend et le spec.
    model_config = {"populate_by_name": True}

    candidate_id: str
    strategy: str
    target: Target | None = None
    antigen: AntigenDesignerOutput | None = None
    cds: CdsVariant | None = None
    mrna_construct: UtrDesignerOutput | None = Field(default=None, alias="construct")
    structure: StructuralAnalystOutput | None = None
    composite_score: float | None = None
    reasoning_trace: list[str] = Field(default_factory=list)


class RunResult(BaseModel):
    run_id: str
    request: RunRequest
    candidates: list[MRNACandidate] = Field(default_factory=list)
    critic: CriticOutput | None = None
    disclaimer: str = (
        "⚠️ Simulation éducative. Aucune validation biologique. "
        "Ne pas utiliser pour décisions cliniques."
    )
    warnings_aggregated: list[str] = Field(default_factory=list)
