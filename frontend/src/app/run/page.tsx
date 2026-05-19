"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import AgentCard from "@/components/AgentCard";
import AgentDetailModal from "@/components/AgentDetailModal";
import EventLog from "@/components/EventLog";
import { streamRun } from "@/lib/api";
import { useRunStore } from "@/lib/store";

const AGENTS = [
  ["target_selector", "Sélection cible (TAA / mutation / TP53)"],
  ["antigen_designer", "Épitopes 9-mers + MHC-I scoring"],
  ["cds_designer", "Codon optimization (CAI, GC, motifs)"],
  ["utr_designer", "5'UTR HBB + Kozak + 3'UTR + polyA"],
  ["structural_analyst", "ViennaRNA — MFE, Kozak accessibility"],
  ["critic", "Synthèse, blind spots, ranking"],
] as const;

export default function RunPage() {
  const router = useRouter();
  const request = useRunStore((s) => s.request);
  const events = useRunStore((s) => s.events);
  const agents = useRunStore((s) => s.agents);
  const finalResult = useRunStore((s) => s.finalResult);
  const isRunning = useRunStore((s) => s.isRunning);
  const startRun = useRunStore((s) => s.startRun);
  const pushEvent = useRunStore((s) => s.pushEvent);
  const endRun = useRunStore((s) => s.endRun);
  const [openAgent, setOpenAgent] = useState<string | null>(null);
  const startedRef = useRef(false);

  useEffect(() => {
    if (!request) {
      router.replace("/design");
      return;
    }
    if (startedRef.current) return;
    startedRef.current = true;

    const ctrl = new AbortController();
    startRun();
    (async () => {
      try {
        for await (const ev of streamRun(request, ctrl.signal)) {
          pushEvent(ev);
        }
      } catch (e) {
        pushEvent({
          type: "run_error",
          ts: Date.now() / 1000,
          data: { error: String(e) },
        });
      } finally {
        endRun();
      }
    })();
    return () => ctrl.abort();
  }, [request, startRun, pushEvent, endRun, router]);

  if (!request) return null;

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Pipeline en cours</h1>
          <p className="text-xs text-ink-muted mt-1 font-mono">
            stratégie : {request.strategy} · sous-type :{" "}
            {request.patient_profile.cancer_subtype} · HLA :{" "}
            {request.patient_profile.hla_type} · mode : {request.run_mode}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`text-xs px-3 py-1 rounded-full font-mono border ${
              isRunning
                ? "bg-accent-bio/10 border-accent-bio text-accent-bio"
                : "bg-bg-subtle border-bg-border text-ink-muted"
            }`}
          >
            {isRunning ? "● running" : "○ stopped"}
          </span>
          {finalResult && (
            <button
              onClick={() => router.push("/run/result")}
              className="btn-primary"
            >
              Voir résultats →
            </button>
          )}
        </div>
      </div>

      {/* Agent grid */}
      <div className="grid md:grid-cols-3 lg:grid-cols-6 gap-3">
        {AGENTS.map(([name, desc]) => {
          const a = agents[name];
          return (
            <AgentCard
              key={name}
              name={name}
              description={desc}
              status={a?.status || "idle"}
              error={a?.error}
              output={a?.output}
              onClick={() => a?.output && setOpenAgent(name)}
            />
          );
        })}
      </div>

      {/* Log + counts */}
      <div className="grid md:grid-cols-3 gap-4">
        <div className="md:col-span-2">
          <h2 className="text-sm font-mono text-ink-muted mb-2">Event log</h2>
          <EventLog events={events} />
        </div>
        <div className="card p-4 space-y-3 text-sm">
          <h3 className="font-mono text-ink-muted text-xs">Compteurs</h3>
          <Counter label="Événements" value={events.length} />
          <Counter
            label="Agents terminés"
            value={Object.values(agents).filter((a) => a.status === "done").length}
          />
          <Counter
            label="Agents en erreur"
            value={
              Object.values(agents).filter((a) => a.status === "error").length
            }
            danger
          />
          <div className="pt-3 border-t border-bg-border">
            <a
              href={`data:application/json;charset=utf-8,${encodeURIComponent(
                JSON.stringify(events, null, 2),
              )}`}
              download="events.json"
              className="text-xs text-accent-bio hover:underline"
            >
              ⬇ exporter events.json
            </a>
          </div>
        </div>
      </div>

      {openAgent && agents[openAgent]?.output && (
        <AgentDetailModal
          agentName={openAgent}
          output={agents[openAgent].output!}
          onClose={() => setOpenAgent(null)}
        />
      )}
    </div>
  );
}

function Counter({
  label,
  value,
  danger,
}: {
  label: string;
  value: number;
  danger?: boolean;
}) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-ink-muted text-xs">{label}</span>
      <span
        className={`font-mono font-semibold ${
          danger && value > 0 ? "text-accent-coral" : "text-ink-primary"
        }`}
      >
        {value}
      </span>
    </div>
  );
}
