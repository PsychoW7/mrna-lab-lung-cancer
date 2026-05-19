"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { useRunStore } from "@/lib/store";
import type { RunRequest } from "@/lib/api";

const DRIVER_MUTATIONS = [
  "KRAS_G12C",
  "KRAS_G12D",
  "TP53_R175H",
  "EGFR_L858R",
  "EGFR_T790M",
  "BRAF_V600E",
];

const HLA_OPTIONS = [
  "HLA-A*02:01",
  "HLA-A*01:01",
  "HLA-A*03:01",
  "HLA-B*07:02",
];

export default function DesignWizard() {
  const router = useRouter();
  const setRequest = useRunStore((s) => s.setRequest);
  const reset = useRunStore((s) => s.reset);
  const [step, setStep] = useState(1);

  const [strategy, setStrategy] = useState<RunRequest["strategy"]>("auto");
  const [subtype, setSubtype] = useState<RunRequest["patient_profile"]["cancer_subtype"]>(
    "NSCLC_adenocarcinoma",
  );
  const [stage, setStage] = useState<RunRequest["patient_profile"]["stage"]>("III");
  const [hla, setHla] = useState<string>("HLA-A*02:01");
  const [tmb, setTmb] = useState<string>("");
  const [mutations, setMutations] = useState<string[]>([]);
  const [gcMin, setGcMin] = useState(50);
  const [gcMax, setGcMax] = useState(65);
  const [modU, setModU] = useState<"m1Psi" | "pseudoU" | "none">("m1Psi");
  const [mode, setMode] = useState<"quick" | "deep">("quick");

  const toggleMutation = (m: string) =>
    setMutations((arr) => (arr.includes(m) ? arr.filter((x) => x !== m) : [...arr, m]));

  const launch = () => {
    const req: RunRequest = {
      strategy,
      patient_profile: {
        cancer_subtype: subtype,
        stage,
        driver_mutations: mutations,
        hla_type: hla,
        tmb: tmb ? parseFloat(tmb) : null,
      },
      design_constraints: {
        max_cds_length: 2400,
        gc_content_target: [gcMin / 100, gcMax / 100],
        avoid_restriction_sites: ["EcoRI", "BamHI"],
        uridine_modification: modU,
      },
      run_mode: mode,
      n_candidates: 1,
    };
    reset();
    setRequest(req);
    router.push("/run");
  };

  return (
    <div className="max-w-3xl mx-auto animate-fade-in">
      <h1 className="text-3xl font-bold mb-2">Design wizard</h1>
      <p className="text-ink-muted mb-8">
        3 étapes — stratégie, profil patient, contraintes. Tout est modifiable
        ensuite.
      </p>

      {/* Progress */}
      <div className="flex items-center gap-2 mb-10">
        {[1, 2, 3].map((n) => (
          <div key={n} className="flex-1 flex items-center gap-2">
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center font-mono text-xs font-semibold border ${
                step >= n
                  ? "bg-accent-bio text-bg-base border-accent-bio"
                  : "bg-bg-subtle border-bg-border text-ink-dim"
              }`}
            >
              {n}
            </div>
            {n < 3 && (
              <div
                className={`flex-1 h-px ${
                  step > n ? "bg-accent-bio" : "bg-bg-border"
                }`}
              />
            )}
          </div>
        ))}
      </div>

      {step === 1 && (
        <div className="card p-6 space-y-6 animate-slide-up">
          <div>
            <h2 className="font-semibold mb-1">Stratégie</h2>
            <p className="text-ink-muted text-sm mb-4">
              `auto` choisit pour vous selon le profil patient.
            </p>
            <div className="grid grid-cols-2 gap-2">
              {[
                ["auto", "Auto", "L'orchestrateur décide"],
                ["personalized_neoantigen", "Néoantigène", "Type mRNA-4157"],
                ["shared_TAA", "TAA partagés", "Type BNT116"],
                ["tumor_suppressor_replacement", "TP53 réintroduit", "Thérapie génique"],
              ].map(([val, label, sub]) => (
                <button
                  key={val}
                  onClick={() => setStrategy(val as RunRequest["strategy"])}
                  className={`text-left p-4 rounded-lg border transition-all ${
                    strategy === val
                      ? "bg-accent-bio/10 border-accent-bio"
                      : "bg-bg-subtle border-bg-border hover:border-ink-dim"
                  }`}
                >
                  <div className="font-medium text-sm">{label}</div>
                  <div className="text-xs text-ink-muted mt-1">{sub}</div>
                </button>
              ))}
            </div>
          </div>
          <div className="flex justify-between">
            <div />
            <button onClick={() => setStep(2)} className="btn-primary">
              Suivant →
            </button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div className="card p-6 space-y-6 animate-slide-up">
          <div>
            <h2 className="font-semibold mb-4">Profil patient</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-ink-muted">Sous-type</label>
                <select
                  value={subtype}
                  onChange={(e) =>
                    setSubtype(e.target.value as RunRequest["patient_profile"]["cancer_subtype"])
                  }
                  className="w-full mt-1 bg-bg-subtle border border-bg-border rounded-md px-3 py-2 text-sm"
                >
                  <option value="NSCLC_adenocarcinoma">NSCLC — Adénocarcinome</option>
                  <option value="NSCLC_squamous">NSCLC — Squameux</option>
                  <option value="SCLC">SCLC</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-ink-muted">Stade</label>
                <select
                  value={stage}
                  onChange={(e) =>
                    setStage(e.target.value as RunRequest["patient_profile"]["stage"])
                  }
                  className="w-full mt-1 bg-bg-subtle border border-bg-border rounded-md px-3 py-2 text-sm"
                >
                  {["I", "II", "III", "IV"].map((s) => (
                    <option key={s} value={s}>
                      Stage {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs text-ink-muted">HLA</label>
                <select
                  value={hla}
                  onChange={(e) => setHla(e.target.value)}
                  className="w-full mt-1 bg-bg-subtle border border-bg-border rounded-md px-3 py-2 text-sm font-mono"
                >
                  {HLA_OPTIONS.map((h) => (
                    <option key={h} value={h}>
                      {h}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs text-ink-muted">TMB (mut/Mb, optionnel)</label>
                <input
                  type="text"
                  value={tmb}
                  onChange={(e) => setTmb(e.target.value)}
                  placeholder="10.5"
                  className="w-full mt-1 bg-bg-subtle border border-bg-border rounded-md px-3 py-2 text-sm"
                />
              </div>
            </div>
          </div>
          <div>
            <label className="text-xs text-ink-muted block mb-2">
              Mutations driver (optionnel — si vide, mode shared_TAA conseillé)
            </label>
            <div className="flex flex-wrap gap-2">
              {DRIVER_MUTATIONS.map((m) => (
                <button
                  key={m}
                  onClick={() => toggleMutation(m)}
                  className={`px-3 py-1.5 rounded-md text-xs font-mono border transition-colors ${
                    mutations.includes(m)
                      ? "bg-accent-plasma/20 border-accent-plasma text-accent-plasma"
                      : "bg-bg-subtle border-bg-border text-ink-muted hover:border-ink-dim"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
          <div className="flex justify-between">
            <button onClick={() => setStep(1)} className="btn-secondary">
              ← Retour
            </button>
            <button onClick={() => setStep(3)} className="btn-primary">
              Suivant →
            </button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div className="card p-6 space-y-6 animate-slide-up">
          <div>
            <h2 className="font-semibold mb-4">Contraintes de design</h2>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-ink-muted">
                  %GC cible : {gcMin}% – {gcMax}%
                </label>
                <div className="flex items-center gap-3 mt-2">
                  <input
                    type="range"
                    min={30}
                    max={70}
                    value={gcMin}
                    onChange={(e) => setGcMin(Number(e.target.value))}
                    className="flex-1"
                  />
                  <input
                    type="range"
                    min={50}
                    max={85}
                    value={gcMax}
                    onChange={(e) => setGcMax(Number(e.target.value))}
                    className="flex-1"
                  />
                </div>
              </div>
              <div>
                <label className="text-xs text-ink-muted">
                  Modification uridine
                </label>
                <div className="grid grid-cols-3 gap-2 mt-2">
                  {(["m1Psi", "pseudoU", "none"] as const).map((v) => (
                    <button
                      key={v}
                      onClick={() => setModU(v)}
                      className={`py-2 px-3 rounded-md text-xs font-mono border ${
                        modU === v
                          ? "bg-accent-bio/10 border-accent-bio text-accent-bio"
                          : "bg-bg-subtle border-bg-border text-ink-muted"
                      }`}
                    >
                      {v}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="text-xs text-ink-muted">Mode d'analyse</label>
                <div className="grid grid-cols-2 gap-2 mt-2">
                  {(["quick", "deep"] as const).map((v) => (
                    <button
                      key={v}
                      onClick={() => setMode(v)}
                      className={`py-2 px-3 rounded-md text-xs border ${
                        mode === v
                          ? "bg-accent-plasma/10 border-accent-plasma text-accent-plasma"
                          : "bg-bg-subtle border-bg-border text-ink-muted"
                      }`}
                    >
                      <div className="font-medium">{v}</div>
                      <div className="text-[10px] mt-0.5">
                        {v === "quick" ? "5 agents, pas de critic" : "6 agents (critic inclus)"}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
          <div className="flex justify-between">
            <button onClick={() => setStep(2)} className="btn-secondary">
              ← Retour
            </button>
            <button onClick={launch} className="btn-primary">
              🚀 Lancer le pipeline
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
