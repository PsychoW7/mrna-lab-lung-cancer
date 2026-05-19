"use client";

interface Props {
  agentName: string;
  output: Record<string, unknown>;
  onClose: () => void;
}

export default function AgentDetailModal({
  agentName,
  output,
  onClose,
}: Props) {
  return (
    <div
      className="fixed inset-0 z-50 bg-bg-base/85 backdrop-blur-sm flex items-center justify-center p-4 animate-fade-in"
      onClick={onClose}
    >
      <div
        className="card max-w-3xl w-full max-h-[85vh] overflow-y-auto p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-mono text-lg">{agentName}</h3>
          <button
            onClick={onClose}
            className="text-ink-muted hover:text-ink-primary text-xl leading-none"
          >
            ×
          </button>
        </div>
        <pre className="text-[11px] font-mono whitespace-pre-wrap bg-bg-base/60 p-4 rounded-md border border-bg-border max-h-[60vh] overflow-auto">
          {JSON.stringify(output, null, 2)}
        </pre>
      </div>
    </div>
  );
}
