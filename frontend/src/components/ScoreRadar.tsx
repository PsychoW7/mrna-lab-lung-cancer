"use client";

interface Score {
  label: string;
  value: number; // 0-1
  raw?: string;
}

interface Props {
  scores: Score[];
  size?: number;
}

/** Radar chart SVG natif (pas de Plotly). */
export default function ScoreRadar({ scores, size = 280 }: Props) {
  const n = scores.length;
  if (n < 3) {
    return (
      <div className="text-xs text-ink-muted">
        Au moins 3 axes nécessaires pour le radar
      </div>
    );
  }
  const cx = size / 2;
  const cy = size / 2;
  const r = size / 2 - 40;
  const angleStep = (Math.PI * 2) / n;

  const pointFor = (i: number, mag: number) => {
    const a = i * angleStep - Math.PI / 2;
    return [cx + Math.cos(a) * r * mag, cy + Math.sin(a) * r * mag] as const;
  };

  const polyPoints = scores
    .map((s, i) => pointFor(i, Math.max(0, Math.min(1, s.value))))
    .map(([x, y]) => `${x},${y}`)
    .join(" ");

  return (
    <div className="card p-4">
      <h3 className="font-mono text-sm mb-3">Scores composite</h3>
      <svg viewBox={`0 0 ${size} ${size}`} className="w-full max-w-sm mx-auto">
        {/* grille concentrique */}
        {[0.25, 0.5, 0.75, 1].map((mag) => (
          <polygon
            key={mag}
            points={scores
              .map((_, i) => pointFor(i, mag))
              .map(([x, y]) => `${x},${y}`)
              .join(" ")}
            fill="none"
            stroke="#262638"
            strokeWidth="0.5"
          />
        ))}
        {/* axes */}
        {scores.map((_, i) => {
          const [x, y] = pointFor(i, 1);
          return (
            <line
              key={i}
              x1={cx}
              y1={cy}
              x2={x}
              y2={y}
              stroke="#262638"
              strokeWidth="0.5"
            />
          );
        })}
        {/* polygone des scores */}
        <polygon
          points={polyPoints}
          fill="rgba(0, 217, 126, 0.15)"
          stroke="#00d97e"
          strokeWidth="1.5"
        />
        {/* labels */}
        {scores.map((s, i) => {
          const [x, y] = pointFor(i, 1.15);
          return (
            <text
              key={i}
              x={x}
              y={y}
              fill="#a1a1aa"
              fontSize="10"
              textAnchor="middle"
              dominantBaseline="middle"
              fontFamily="JetBrains Mono"
            >
              {s.label}
            </text>
          );
        })}
      </svg>
      <ul className="mt-3 space-y-1 text-xs">
        {scores.map((s) => (
          <li key={s.label} className="flex justify-between">
            <span className="text-ink-muted">{s.label}</span>
            <span className="font-mono">{s.raw ?? s.value.toFixed(2)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
