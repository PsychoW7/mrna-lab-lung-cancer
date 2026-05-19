export default function AboutPage() {
  return (
    <article className="prose prose-invert max-w-3xl mx-auto animate-fade-in space-y-6">
      <h1 className="text-3xl font-bold">À propos & limites</h1>

      <section className="card p-6">
        <h2 className="text-lg font-semibold mb-3">Ce qu'est mRNA Lab</h2>
        <p className="text-ink-muted text-sm leading-relaxed">
          Une simulation éducative — pas un outil clinique, pas un outil de
          recherche pré-clinique. Le pipeline orchestre Claude (Anthropic)
          autour de 6 sous-agents spécialisés. Chaque agent combine des outils
          bioinfo gratuits (NCBI E-utilities, UniProt, ViennaRNA, MHCflurry)
          et une décision LLM contextuelle. Objectif : pédagogie sur les
          étapes de conception d'un ARNm thérapeutique anti-cancer pulmonaire.
        </p>
      </section>

      <section className="card p-6 border-accent-amber/30 bg-accent-amber/5">
        <h2 className="text-lg font-semibold text-accent-amber mb-3">
          Ce que mRNA Lab n'est pas
        </h2>
        <ul className="space-y-3 text-sm text-ink-muted leading-relaxed">
          <li>
            <strong className="text-ink-primary">
              Pas de validation in vitro/in vivo.
            </strong>{" "}
            Aucune. Les séquences générées n'ont pas été synthétisées, pas
            testées en cellule, pas en animal. Un PI honnête ne signerait pas
            ces designs sans 6 mois minimum de validation expérimentale.
          </li>
          <li>
            <strong className="text-ink-primary">
              HLA unique testé par défaut (HLA-A*02:01).
            </strong>{" "}
            Couvre ~50% de la population caucasienne, beaucoup moins ailleurs.
            Un vaccin réel doit couvrir un panel multi-HLA.
          </li>
          <li>
            <strong className="text-ink-primary">
              ViennaRNA ne modélise pas tout.
            </strong>{" "}
            Pas de pseudo-knots. Pas de G-quadruplexes. Pas de structure
            tertiaire. Pas d'interaction avec protéines RBP.
          </li>
          <li>
            <strong className="text-ink-primary">Pas de modélisation delivery.</strong>{" "}
            LNP, biodistribution, demi-vie pulmonaire, internalisation par les
            cellules dendritiques pulmonaires — tout cela n'est pas prédit.
          </li>
          <li>
            <strong className="text-ink-primary">
              Pas d'immunogénicité innée.
            </strong>{" "}
            Activation TLR7/8, RIG-I, MDA5 — la modification m1ψ atténue ces
            réponses mais l'outil ne quantifie rien.
          </li>
          <li>
            <strong className="text-ink-primary">
              Codon usage humain agrégé.
            </strong>{" "}
            Pas tissu-spécifique. Hépatocyte ≠ cellule pulmonaire en terme de
            biais codonique.
          </li>
          <li>
            <strong className="text-ink-primary">
              MHCflurry/IEDB optionnels.
            </strong>{" "}
            Si non installés, l'outil tombe sur une heuristique P2/P9 calibrée
            UNIQUEMENT pour HLA-A*02:01 — score qualitatif, pas IC50.
          </li>
          <li>
            <strong className="text-ink-primary">COSMIC non utilisé en direct.</strong>{" "}
            La licence COSMIC est requise pour son API. On utilise des
            agrégations publiques TCGA + MSK-IMPACT — datées de 2-5 ans selon
            les sources.
          </li>
          <li>
            <strong className="text-ink-primary">
              Claude peut halluciner.
            </strong>{" "}
            Les prompts imposent de citer les sources NCBI/UniProt/PMID et
            interdisent l'invention. Mais aucun garde-fou n'est parfait. Les
            warnings du pipeline sont à lire.
          </li>
        </ul>
      </section>

      <section className="card p-6">
        <h2 className="text-lg font-semibold mb-3">Sources bioinfo</h2>
        <ul className="space-y-2 text-sm text-ink-muted">
          <li>
            <strong className="text-ink-primary">NCBI E-utilities</strong> —
            Gene, Protein, Nucleotide. Politesse : email requis, rate limit
            3 req/s sans API key.
          </li>
          <li>
            <strong className="text-ink-primary">UniProt</strong> — séquences
            protéiques canoniques, annotations fonctionnelles.
          </li>
          <li>
            <strong className="text-ink-primary">ViennaRNA</strong> —
            repliement secondaire, MFE, partition function. Optionnel.
          </li>
          <li>
            <strong className="text-ink-primary">MHCflurry</strong> — prédiction
            d'affinité MHC-I pan-allèle. Optionnel.
          </li>
          <li>
            <strong className="text-ink-primary">IEDB</strong> — Tools API
            pour validation croisée des épitopes.
          </li>
        </ul>
      </section>

      <section className="card p-6">
        <h2 className="text-lg font-semibold mb-3">Stack technique</h2>
        <ul className="space-y-2 text-sm text-ink-muted font-mono">
          <li>Backend : FastAPI + Anthropic SDK + ViennaRNA (optionnel)</li>
          <li>Frontend : Next.js 14 + Tailwind + zustand</li>
          <li>LLM orchestrateur : claude-opus-4-7 (adaptive thinking)</li>
          <li>LLM sous-agents : claude-sonnet-4-6</li>
          <li>Streaming : Server-Sent Events</li>
        </ul>
      </section>

      <section className="card p-6 border-accent-coral/30 bg-accent-coral/5">
        <h2 className="text-lg font-semibold text-accent-coral mb-3">
          Usage interdit
        </h2>
        <p className="text-sm text-ink-muted leading-relaxed">
          Ne pas utiliser pour prescription. Ne pas utiliser pour synthèse
          commandée à un fournisseur d'ARN. Ne pas utiliser pour injection
          en cellule, animal ou humain. Outil pédagogique exclusivement —
          tout autre usage est de votre responsabilité.
        </p>
      </section>
    </article>
  );
}
