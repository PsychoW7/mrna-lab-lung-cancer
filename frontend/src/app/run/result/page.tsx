"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import ScoreRadar from "@/components/ScoreRadar";
import StructureView from "@/components/StructureView";
import { useRunStore } from "@/lib/store";

interface Candidate {
  candidate_id: string;
  strategy: string;
  target?: { name: string; uniprot_id?: string; rationale?: string };
  antigen?: {
    epitopes?: Array<{ sequence: string; ic50_nm?: number | null; qualitative_score?: number; hla?: string }>;
    polyepitope_protein?: string;
    linker_strategy?: string;
  };
  cds?: {
    cds_sequence: string;
    cai: number;
    gc_content_global: number;
    issues?: string[];
    restriction_sites_found?: Array<{ enzyme: string; position: number }>;
  };
  construct?: {
    full_construct_rna: string;
    components?: Record<string, unknown>;
    total_length_nt: number;
    modifications?: string[];
    warnings?: string[];
  };
  structure?: {
    viennarna_available: boolean;
    global_mfe_kcal_mol?: number | null;
    global_dot_bracket?: string | null;
    kozak_accessibility?: number | null;
    hotspots_unstable?: Array<{ position: number; issue?: string }>;
  };
  reasoning_trace?: string[];
  composite_score?: number | null;
}

interface ResultData {
  run_id: string;
  candidates: Candidate[];
  critic?: {
    candidates_ranking?: Array<{ id: string; composite_score: number; rank: number; rationale?: string }>;
    per_candidate_critique?: Array<{
      id: string;
      strengths: string[];
      weaknesses: string[];
      blind_spots: string[];
      would_a_pi_approve: string;
    }>;
    overall_disclaimer?: string;
  };
  warnings_aggregated?: string[];
}

export default function ResultPage() {
  const router = useRouter();
  const finalResult = useRunStore((s) => s.finalResult);
  const [activeCandIdx, setActiveCandIdx] = useState(0);

  useEffect(() => {
    if (!finalResult) router.replace("/design");
  }, [finalResult, router]);

  // IMPORTANT : tous les hooks AVANT les early returns (Rules of Hooks).
  const result = finalResult as unknown as ResultData | null;
  const cand: Candidate | undefined = result?.candidates?.[activeCandIdx];

  const scores = useMemo(() => {
    if (!cand) return [];
    const cai = cand.cds?.cai ?? 0;
    const gc = cand.cds?.gc_content_global ?? 0;
    const gcInTarget =
      gc >= 0.5 && gc <= 0.65
        ? 1
        : Math.max(0, 1 - Math.abs(gc - 0.575) * 4);
    const koz = cand.structure?.kozak_accessibility ?? 0;
    const mfe = cand.structure?.global_mfe_kcal_mol;
    const mfeNorm =
      mfe !== null && mfe !== undefined && cand.construct?.total_length_nt
        ? Math.max(
            0,
            Math.min(1, 1 - Math.abs(mfe / cand.construct.total_length_nt / 0.4)),
          )
        : 0;
    const epAvg =
      cand.antigen?.epitopes && cand.antigen.epitopes.length > 0
        ? cand.antigen.epitopes.reduce(
            (a, e) => a + (e.qualitative_score ?? 0),
            0,
          ) / cand.antigen.epitopes.length
        : 0;
    const lenScore =
      cand.construct?.total_length_nt && cand.construct.total_length_nt > 0
        ? Math.max(
            0,
            Math.min(
              1,
              1 - Math.abs(cand.construct.total_length_nt - 1800) / 3000,
            ),
          )
        : 0;
    return [
      { label: "CAI", value: cai, raw: cai.toFixed(2) },
      { label: "%GC", value: gcInTarget, raw: `${(gc * 100).toFixed(0)}%` },
      { label: "Kozak", value: koz, raw: koz.toFixed(2) },
      {
        label: "MFE/nt",
        value: mfeNorm,
        raw: mfe !== null && mfe !== undefined ? mfe.toFixed(0) : "n/a",
      },
      { label: "Épitopes", value: epAvg, raw: epAvg.toFixed(2) },
      {
        label: "Longueur",
        value: lenScore,
        raw: `${cand.construct?.total_length_nt ?? 0} nt`,
      },
    ];
  }, [cand]);

  if (!result) return null;
  if (!cand) {
    return (
      <div className="card p-6 text-center text-ink-muted">
        Aucun candidat dans le résultat final.
      </div>
    );
  }

  const critique = result.critic?.per_candidate_critique?.find(
    (c) => c.id === cand.candidate_id,
  );

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold">Candidat ARNm</h1>
          <p className="text-xs text-ink-muted font-mono mt-1">
            run_id : {result.run_id?.slice(0, 8)} · {result.candidates.length}{" "}
            candidat(s) généré(s)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link href="/design" className="btn-secondary">
            Nouveau run
          </Link>
          <a
            href={`data:application/json;charset=utf-8,${encodeURIComponent(
              JSON.stringify(result, null, 2),
            )}`}
            download={`mrna_candidate_${result.run_id?.slice(0, 8)}.json`}
            className="btn-primary"
          >
            ⬇ Télécharger JSON
          </a>
        </div>
      </div>

      {/* Candidate selector */}
      {result.candidates.length > 1 && (
        <div className="flex gap-2">
          {result.candidates.map((c, i) => (
            <button
              key={c.candidate_id}
              onClick={() => setActiveCandIdx(i)}
              className={`px-4 py-2 rounded-md text-sm font-mono border ${
                activeCandIdx === i
                  ? "bg-accent-bio/10 border-accent-bio text-accent-bio"
                  : "bg-bg-subtle border-bg-border"
              }`}
            >
              {c.candidate_id}
              {c.composite_score && ` · ${c.composite_score.toFixed(2)}`}
            </button>
          ))}
        </div>
      )}

      {/* Header card */}
      <div className="card p-6">
        <div className="flex items-center justify-between flex-wrap gap-4">
          <div>
            <div className="text-xs text-ink-muted font-mono mb-1">CIBLE</div>
            <h2 className="text-xl font-semibold">
              {cand.target?.name || "—"}
            </h2>
            {cand.target?.uniprot_id && (
              <a
                href={`https://www.uniprot.org/uniprotkb/${cand.target.uniprot_id}`}
                target="_blank"
                className="text-xs text-accent-bio hover:underline font-mono"
              >
                UniProt {cand.target.uniprot_id} →
              </a>
            )}
          </div>
          <div className="text-right">
            <div className="text-xs text-ink-muted font-mono mb-1">
              STRATÉGIE
            </div>
            <div className="font-mono text-accent-plasma">{cand.strategy}</div>
          </div>
        </div>
        {cand.target?.rationale && (
          <p className="text-sm text-ink-muted mt-4 leading-relaxed">
            {cand.target.rationale}
          </p>
        )}
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {/* Radar */}
        <ScoreRadar scores={scores} />

        {/* Critique */}
        {critique ? (
          <div className="card p-4 space-y-3 text-sm">
            <h3 className="font-mono text-sm">Critique (mode deep)</h3>
            {critique.strengths.length > 0 && (
              <div>
                <div className="text-xs text-accent-bio font-mono mb-1">
                  ✓ Forces
                </div>
                <ul className="space-y-0.5 text-xs">
                  {critique.strengths.map((s, i) => (
                    <li key={i} className="text-ink-muted">
                      • {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {critique.weaknesses.length > 0 && (
              <div>
                <div className="text-xs text-accent-coral font-mono mb-1">
                  ✗ Faiblesses
                </div>
                <ul className="space-y-0.5 text-xs">
                  {critique.weaknesses.map((s, i) => (
                    <li key={i} className="text-ink-muted">
                      • {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {critique.blind_spots.length > 0 && (
              <div>
                <div className="text-xs text-accent-amber font-mono mb-1">
                  ? Blind spots
                </div>
                <ul className="space-y-0.5 text-xs">
                  {critique.blind_spots.map((s, i) => (
                    <li key={i} className="text-ink-muted">
                      • {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="pt-2 border-t border-bg-border">
              <span className="text-xs text-ink-muted">PI approval :</span>{" "}
              <span className="text-xs font-medium">
                {critique.would_a_pi_approve}
              </span>
            </div>
          </div>
        ) : (
          <div className="card p-4 text-sm text-ink-muted">
            Aucune critique disponible. Lancer en mode <code>deep</code> pour
            obtenir l'analyse du critic.
          </div>
        )}
      </div>

      {/* Structure */}
      {cand.structure?.viennarna_available && cand.structure.global_dot_bracket ? (
        <StructureView
          dotBracket={cand.structure.global_dot_bracket}
          sequence={cand.construct?.full_construct_rna || ""}
          hotspots={cand.structure.hotspots_unstable || []}
          mfe={cand.structure.global_mfe_kcal_mol}
        />
      ) : (
        <div className="card p-4 text-sm text-ink-muted">
          <span className="text-accent-amber">⚠</span> Structure secondaire
          indisponible — ViennaRNA non installé sur le backend.
        </div>
      )}

      {/* Construct */}
      <div className="card p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="font-mono text-sm">
            Construct ARN ({cand.construct?.total_length_nt ?? 0} nt)
          </h3>
          {cand.construct?.modifications &&
            cand.construct.modifications.length > 0 && (
              <span className="text-xs text-accent-plasma font-mono">
                {cand.construct.modifications.join(" · ")}
              </span>
            )}
        </div>
        <div className="seq-block bg-bg-base/60 p-3 rounded-md border border-bg-border max-h-48 overflow-y-auto">
          {chunkSeq(cand.construct?.full_construct_rna || "", 60)}
        </div>
        <div className="mt-3 grid grid-cols-2 md:grid-cols-4 gap-2 text-xs">
          <Metric label="CAI" value={cand.cds?.cai.toFixed(3) ?? "—"} />
          <Metric
            label="%GC"
            value={
              cand.cds?.gc_content_global
                ? `${(cand.cds.gc_content_global * 100).toFixed(1)}%`
                : "—"
            }
          />
          <Metric
            label="Épitopes"
            value={`${cand.antigen?.epitopes?.length ?? 0}`}
          />
          <Metric
            label="ΔG"
            value={
              cand.structure?.global_mfe_kcal_mol !== undefined &&
              cand.structure?.global_mfe_kcal_mol !== null
                ? `${cand.structure.global_mfe_kcal_mol.toFixed(0)} kcal/mol`
                : "—"
            }
          />
        </div>
      </div>

      {/* Epitopes */}
      {cand.antigen?.epitopes && cand.antigen.epitopes.length > 0 && (
        <div className="card p-4">
          <h3 className="font-mono text-sm mb-3">
            Épitopes retenus ({cand.antigen.epitopes.length}) · linker{" "}
            <span className="text-accent-plasma">
              {cand.antigen.linker_strategy}
            </span>
          </h3>
          <div className="space-y-1">
            {cand.antigen.epitopes.map((e, i) => (
              <div
                key={i}
                className="flex items-center justify-between text-xs font-mono"
              >
                <span>{e.sequence}</span>
                <span className="text-ink-muted">
                  HLA {e.hla} · score {e.qualitative_score?.toFixed(2)}
                  {e.ic50_nm !== null && e.ic50_nm !== undefined
                    ? ` · IC50 ${e.ic50_nm.toFixed(0)} nM`
                    : ""}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Trace */}
      {cand.reasoning_trace && cand.reasoning_trace.length > 0 && (
        <div className="card p-4">
          <h3 className="font-mono text-sm mb-3 text-ink-muted">
            Reasoning trace
          </h3>
          <ol className="space-y-1 text-xs text-ink-muted">
            {cand.reasoning_trace.map((t, i) => (
              <li key={i}>
                <span className="text-accent-bio font-mono mr-2">{i + 1}.</span>
                {t}
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Aggregated warnings */}
      {result.warnings_aggregated && result.warnings_aggregated.length > 0 && (
        <div className="card p-4 border-accent-amber/30 bg-accent-amber/5">
          <h3 className="text-accent-amber font-semibold text-sm mb-2">
            Avertissements ({result.warnings_aggregated.length})
          </h3>
          <ul className="text-xs space-y-1 text-ink-muted">
            {result.warnings_aggregated.map((w, i) => (
              <li key={i}>• {w}</li>
            ))}
          </ul>
        </div>
      )}

      {result.critic?.overall_disclaimer && (
        <div className="card p-4 border-accent-coral/30 bg-accent-coral/5 text-xs text-ink-muted">
          <strong className="text-accent-coral block mb-1">Disclaimer :</strong>
          {result.critic.overall_disclaimer}
        </div>
      )}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-bg-subtle p-2 rounded-md border border-bg-border">
      <div className="text-[10px] text-ink-muted font-mono uppercase">
        {label}
      </div>
      <div className="font-mono text-sm mt-0.5">{value}</div>
    </div>
  );
}

function chunkSeq(seq: string, size: number): string {
  if (!seq) return "—";
  const parts: string[] = [];
  for (let i = 0; i < seq.length; i += size) parts.push(seq.slice(i, i + size));
  return parts.join("\n");
}
