"use client";

import type { AgentStatus } from "@/lib/store";

interface Props {
  name: string;
  status: AgentStatus;
  description: string;
  error?: string;
  output?: Record<string, unknown>;
  onClick?: () => void;
}

const STATUS_LABEL: Record<AgentStatus, string> = {
  idle: "En attente",
  running: "En cours…",
  done: "Terminé",
  error: "Échec",
};

const STATUS_DOT: Record<AgentStatus, string> = {
  idle: "bg-ink-dim",
  running: "bg-accent-bio animate-pulse",
  done: "bg-accent-plasma",
  error: "bg-accent-coral",
};

export default function AgentCard({
  name,
  status,
  description,
  error,
  output,
  onClick,
}: Props) {
  const cls =
    status === "running"
      ? "agent-active animate-glow"
      : status === "done"
        ? "agent-done"
        : status === "error"
          ? "agent-error"
          : "";

  return (
    <button
      onClick={onClick}
      disabled={!output && !error}
      className={`card p-4 text-left transition-all w-full ${cls} ${
        output || error ? "cursor-pointer hover:scale-[1.01]" : "cursor-default"
      }`}
    >
      <div className="flex items-center justify-between mb-1">
        <span className="font-mono text-sm">{name}</span>
        <span className="flex items-center gap-2 text-[10px] text-ink-muted">
          <span className={`w-1.5 h-1.5 rounded-full ${STATUS_DOT[status]}`} />
          {STATUS_LABEL[status]}
        </span>
      </div>
      <p className="text-xs text-ink-muted leading-relaxed">{description}</p>
      {error && (
        <p className="text-xs text-accent-coral mt-2 font-mono truncate">
          {error}
        </p>
      )}
      {status === "done" && output && (
        <p className="text-[10px] text-accent-plasma mt-2 font-mono">
          ▸ cliquer pour voir le détail
        </p>
      )}
    </button>
  );
}
