"use client";

interface Props {
  dotBracket: string;
  sequence: string;
  hotspots?: { position: number; issue?: string }[];
  mfe?: number | null;
}

/**
 * Visualisation 2D simplifiée d'un dot-bracket en SVG.
 * Pas de mise en page automatique de forna — on dessine une représentation
 * linéaire avec arcs pour les paires de bases, plus liste de hotspots.
 */
export default function StructureView({
  dotBracket,
  sequence,
  hotspots = [],
  mfe,
}: Props) {
  if (!dotBracket) {
    return (
      <div className="card p-4 text-sm text-ink-muted italic">
        Pas de structure secondaire à afficher (ViennaRNA indisponible).
      </div>
    );
  }

  const pairs = parseBasePairs(dotBracket);
  const len = dotBracket.length;
  const width = 1200;
  const height = 220;
  const padX = 20;
  const usableW = width - 2 * padX;
  const xOf = (i: number) => padX + (i / Math.max(len - 1, 1)) * usableW;

  const hotPos = new Set(hotspots.map((h) => h.position));

  return (
    <div className="card p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="font-mono text-sm">Structure secondaire</h3>
        {mfe !== null && mfe !== undefined && (
          <span className="text-xs font-mono text-accent-bio">
            ΔG = {mfe.toFixed(1)} kcal/mol
          </span>
        )}
      </div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full bg-bg-base/40 rounded-md border border-bg-border"
      >
        {/* Base line */}
        <line
          x1={padX}
          y1={height - 30}
          x2={width - padX}
          y2={height - 30}
          stroke="#262638"
          strokeWidth="1"
        />
        {/* Arcs pour les paires */}
        {pairs.map(([i, j], k) => {
          const x1 = xOf(i);
          const x2 = xOf(j);
          const cx = (x1 + x2) / 2;
          const arcHeight = Math.min(
            height - 50,
            ((j - i) / len) * (height - 50) * 1.2 + 30,
          );
          const cy = height - 30 - arcHeight;
          return (
            <path
              key={k}
              d={`M ${x1} ${height - 30} Q ${cx} ${cy} ${x2} ${height - 30}`}
              stroke="rgba(0, 217, 126, 0.35)"
              strokeWidth="0.7"
              fill="none"
            />
          );
        })}
        {/* Hotspots */}
        {hotspots.map((h, k) => (
          <circle
            key={k}
            cx={xOf(h.position)}
            cy={height - 30}
            r="3.5"
            fill="#ef4444"
          />
        ))}
        {/* Position markers tous les 250 nt */}
        {Array.from({ length: Math.floor(len / 250) + 1 }).map((_, k) => {
          const pos = k * 250;
          return (
            <g key={k}>
              <line
                x1={xOf(pos)}
                y1={height - 30}
                x2={xOf(pos)}
                y2={height - 24}
                stroke="#71717a"
                strokeWidth="0.5"
              />
              <text
                x={xOf(pos)}
                y={height - 14}
                fill="#71717a"
                fontSize="9"
                textAnchor="middle"
                fontFamily="JetBrains Mono"
              >
                {pos}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="text-xs text-ink-muted">
        {pairs.length} paires de bases · longueur {len} nt
        {hotspots.length > 0 && (
          <>
            {" "}
            ·{" "}
            <span className="text-accent-coral">
              {hotspots.length} hotspot(s)
            </span>
          </>
        )}
      </div>
      {hotspots.length > 0 && (
        <ul className="text-xs space-y-1">
          {hotspots.slice(0, 5).map((h, i) => (
            <li key={i} className="text-accent-coral">
              ▸ position {h.position} : {h.issue}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function parseBasePairs(dotBracket: string): Array<[number, number]> {
  const stack: number[] = [];
  const pairs: Array<[number, number]> = [];
  for (let i = 0; i < dotBracket.length; i++) {
    const c = dotBracket[i];
    if (c === "(") stack.push(i);
    else if (c === ")") {
      const j = stack.pop();
      if (j !== undefined) pairs.push([j, i]);
    }
  }
  return pairs;
}
