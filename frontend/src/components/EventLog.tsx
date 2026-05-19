"use client";

import { useEffect, useRef } from "react";
import type { PipelineEvent } from "@/lib/api";

interface Props {
  events: PipelineEvent[];
}

const COLOR: Record<string, string> = {
  run_start: "text-accent-bio",
  agent_start: "text-accent-bio",
  agent_done: "text-accent-plasma",
  agent_error: "text-accent-coral",
  candidate_ready: "text-accent-amber",
  final: "text-accent-bio font-bold",
  run_error: "text-accent-coral",
};

export default function EventLog({ events }: Props) {
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [events]);

  return (
    <div className="card p-4 h-[400px] overflow-y-auto terminal-log">
      {events.length === 0 ? (
        <div className="text-ink-dim text-xs italic">
          En attente d'événements…
        </div>
      ) : (
        events.map((ev, i) => {
          const t = new Date(ev.ts * 1000).toLocaleTimeString("fr-FR", {
            hour12: false,
          });
          const cls = COLOR[ev.type] || "text-ink-muted";
          const summary = summarize(ev);
          return (
            <div key={i} className={`${cls} mb-1`}>
              <span className="text-ink-dim text-[10px] mr-2">{t}</span>
              <span className="text-[11px] uppercase tracking-wider mr-2">
                {ev.type}
              </span>
              {ev.agent && (
                <span className="text-[11px] opacity-80 mr-2">
                  [{ev.agent}]
                </span>
              )}
              <span className="text-[11px]">{summary}</span>
            </div>
          );
        })
      )}
      <div ref={endRef} />
    </div>
  );
}

function summarize(ev: PipelineEvent): string {
  const d = ev.data as Record<string, unknown>;
  if (ev.type === "run_start") {
    return `strategy=${d.resolved_strategy} run_id=${
      typeof d.run_id === "string" ? d.run_id.slice(0, 8) : "?"
    }`;
  }
  if (ev.type === "agent_done") {
    return `OK`;
  }
  if (ev.type === "agent_error") {
    return String(d.error || "");
  }
  if (ev.type === "candidate_ready") {
    return `candidate ${d.candidate_id} assemblé`;
  }
  if (ev.type === "final") {
    return `pipeline terminé`;
  }
  return "";
}
