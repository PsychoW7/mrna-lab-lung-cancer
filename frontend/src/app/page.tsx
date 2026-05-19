import Link from "next/link";

export default function LandingPage() {
  return (
    <div className="space-y-16 animate-fade-in">
      {/* HERO */}
      <section className="text-center pt-12 pb-20">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-accent-bio/10 border border-accent-bio/30 text-accent-bio text-xs font-mono mb-6">
          <span className="w-1.5 h-1.5 rounded-full bg-accent-bio animate-pulse" />
          MVP éducatif · v0.1
        </div>
        <h1 className="text-5xl md:text-7xl font-bold tracking-tight mb-6">
          Concevoir un ARNm.
          <br />
          <span className="bg-gradient-to-r from-accent-bio via-accent-bio to-accent-plasma bg-clip-text text-transparent">
            Apprendre comment.
          </span>
        </h1>
        <p className="text-lg text-ink-muted max-w-2xl mx-auto leading-relaxed">
          Pipeline orchestré par Claude et 6 sous-agents bioinfo. Cible le
          cancer du poumon (NSCLC). Trois stratégies : néoantigène personnalisé,
          TAA partagés, ou remplacement de suppresseur de tumeur.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-3 mt-10">
          <Link href="/design" className="btn-primary">
            Lancer une simulation →
          </Link>
          <Link href="/about" className="btn-secondary">
            Comprendre les limites
          </Link>
        </div>
      </section>

      {/* STRATEGIES */}
      <section>
        <h2 className="text-2xl font-bold mb-8 text-center">
          Trois stratégies, un même pipeline
        </h2>
        <div className="grid md:grid-cols-3 gap-4">
          <StrategyCard
            tag="mRNA-4157 like"
            title="Néoantigène personnalisé"
            blurb="Encode des épitopes dérivés des mutations driver du patient. Adapté quand le séquençage tumoral est disponible (TMB élevé)."
            color="bg-accent-bio/10 border-accent-bio/30 text-accent-bio"
          />
          <StrategyCard
            tag="BNT116 like"
            title="TAA partagés"
            blurb="Cible CLDN6, PRAME, MAGE-A3, NY-ESO-1, WT1, MUC1. Adapté quand le patient n'a pas de séquençage récent."
            color="bg-accent-plasma/10 border-accent-plasma/30 text-accent-plasma"
          />
          <StrategyCard
            tag="Gene therapy"
            title="Suppresseur de tumeur"
            blurb="Réintroduit TP53 sauvage. Approche de thérapie génique plutôt qu'immunothérapie. Plus simple structurellement."
            color="bg-accent-amber/10 border-accent-amber/30 text-accent-amber"
          />
        </div>
      </section>

      {/* AGENT FLOW */}
      <section>
        <h2 className="text-2xl font-bold mb-8 text-center">
          Le pipeline en 6 étapes
        </h2>
        <div className="grid md:grid-cols-3 gap-3 text-sm">
          {[
            ["1", "target_selector", "Sélectionne la protéine cible (TAA, mutation, TP53)"],
            ["2", "antigen_designer", "9-mers + MHCflurry → polyépitope"],
            ["3", "cds_designer", "Codon optimization (CAI, GC, restriction sites)"],
            ["4", "utr_designer", "5'UTR HBB + Kozak + 3'UTR HBA1 + polyA"],
            ["5", "structural_analyst", "RNAfold MFE + accessibilité Kozak"],
            ["6", "critic", "Synthèse, blind spots, ranking (mode deep)"],
          ].map(([n, name, desc]) => (
            <div key={n} className="card p-4 space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono text-accent-bio">{n}</span>
                <span className="font-mono text-sm">{name}</span>
              </div>
              <p className="text-ink-muted text-xs">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* HONESTY */}
      <section className="card p-6 border-accent-amber/30 bg-accent-amber/5">
        <h3 className="font-semibold text-accent-amber mb-3">
          Ce que cet outil n'est pas
        </h3>
        <ul className="space-y-2 text-sm text-ink-muted">
          <li>
            — Pas de validation in vitro/in vivo. Aucune. Les séquences sortent
            d'algorithmes + d'un LLM, pas d'un labo.
          </li>
          <li>
            — HLA unique testé par défaut. Ne couvre pas la diversité
            populationnelle.
          </li>
          <li>
            — ViennaRNA ne modélise pas pseudo-knots ni G-quadruplexes.
          </li>
          <li>
            — Pas de prédiction de delivery (LNP, biodistribution, immunogénicité
            innée TLR7/8).
          </li>
          <li>
            — Les fréquences mutationnelles viennent d'agrégations TCGA/MSK-IMPACT
            publiques (COSMIC requiert licence).
          </li>
        </ul>
        <Link
          href="/about"
          className="inline-block mt-4 text-accent-amber hover:underline text-sm"
        >
          Liste complète des limites →
        </Link>
      </section>
    </div>
  );
}

function StrategyCard({
  tag,
  title,
  blurb,
  color,
}: {
  tag: string;
  title: string;
  blurb: string;
  color: string;
}) {
  return (
    <div className="card p-6 hover:border-accent-bio/50 transition-colors">
      <div
        className={`inline-block px-2 py-0.5 rounded text-[10px] font-mono border ${color} mb-3`}
      >
        {tag}
      </div>
      <h3 className="font-semibold mb-2">{title}</h3>
      <p className="text-ink-muted text-sm leading-relaxed">{blurb}</p>
    </div>
  );
}
