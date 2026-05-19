# mRNA Lab — Lung Cancer Edition

> ⚠️ **Simulation éducative.** Les séquences générées ne sont pas validées biologiquement. Aucun usage clinique.

Pipeline orchestré par **Claude** + 6 sous-agents bioinfo pour la conception d'ARNm thérapeutique anti-cancer pulmonaire (NSCLC focus). Trois stratégies supportées :

1. **`personalized_neoantigen`** — type mRNA-4157 (Moderna)
2. **`shared_TAA`** — type BNT116 (BioNTech) : CLDN6, PRAME, MAGE-A3, NY-ESO-1, WT1, MUC1
3. **`tumor_suppressor_replacement`** — réintroduction TP53 sauvage

## Architecture

```
backend/
├── main.py                  FastAPI + endpoints SSE
├── orchestrator.py          Coordonne les 6 agents, émet des events
├── llm.py                   Wrapper Claude (adaptive thinking + prompt caching)
├── agents/
│   ├── target_selector.py
│   ├── antigen_designer.py
│   ├── cds_designer.py
│   ├── utr_designer.py
│   ├── structural_analyst.py
│   └── critic.py
├── tools/                   Outils bioinfo (NCBI, UniProt, ViennaRNA, MHC, etc.)
├── prompts/                 System prompts externalisés (.md)
└── models/                  Pydantic schemas

frontend/                    Next.js 14 + Tailwind + zustand
├── src/app/
│   ├── page.tsx             Landing
│   ├── design/page.tsx      Wizard 3 étapes
│   ├── run/page.tsx         Vue streaming SSE en temps réel
│   ├── run/result/page.tsx  Résultat final (radar, structure 2D, JSON)
│   └── about/page.tsx       Limites
└── src/components/          AgentCard, StructureView, ScoreRadar, ...
```

## Setup

### 1. Backend

Prérequis : Python 3.11+.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# (optionnel — beaucoup mieux mais lourd)
pip install ViennaRNA
pip install mhcflurry && mhcflurry-downloads fetch

cp ../.env.example ../.env
# Éditer .env : ajouter ANTHROPIC_API_KEY et NCBI_EMAIL au minimum
```

**Sans `ANTHROPIC_API_KEY`** : le backend tourne en mode "stub" — il retourne
des valeurs par défaut pour les calls LLM et un warning bien voyant. Utile
pour tester l'UI.

**Sans ViennaRNA** : l'agent structural retourne explicitement
`viennarna_available: false` et un message clair. Aucune valeur MFE n'est
inventée.

**Sans MHCflurry** : l'agent antigen utilise une heuristique P2/P9 calibrée
HLA-A\*02:01 uniquement. Aucun IC50 inventé.

### 2. Lancer le backend

```bash
# Depuis la racine du projet
uvicorn backend.main:app --reload --port 8000
```

Endpoints :
- `GET  /api/health`
- `GET  /api/status`         — diagnostique (Claude, ViennaRNA, MHC)
- `POST /api/run`             — pipeline complet, retourne JSON final
- `POST /api/run/stream`      — pipeline en SSE

### 3. Frontend

Prérequis : Node 20+.

```bash
cd frontend
npm install
npm run dev
```

→ http://localhost:3000

## Test rapide (backend uniquement, sans LLM)

```bash
# Avec curl, mode stub
curl -X POST http://localhost:8000/api/run \
  -H "Content-Type: application/json" \
  -d '{
    "strategy": "shared_TAA",
    "patient_profile": {"cancer_subtype": "NSCLC_adenocarcinoma", "stage": "III"},
    "run_mode": "quick",
    "n_candidates": 1
  }'
```

## Limites — affichées en permanence dans l'UI

- Pas de validation in vitro/in vivo
- HLA unique testé par défaut
- ViennaRNA ne prédit pas pseudo-knots ni G-quadruplexes
- Pas de modélisation delivery (LNP, biodistribution pulmonaire)
- Pas d'immunogénicité innée (TLR7/8, RIG-I)
- Néoantigènes basés sur fréquences COSMIC publiques (pas séquençage tumoral réel)
- Codon usage humain agrégé, pas tissu-spécifique
- MHCflurry/IEDB optionnels — fallback heuristique signalé

## Sources

- **NCBI E-utilities** — gene, protein, nucleotide
- **UniProt** — séquences canoniques
- **ViennaRNA** — repliement secondaire (optionnel)
- **MHCflurry** — affinité MHC-I (optionnel)
- **IEDB** — T cell epitope tools (planifié)
- **Anthropic Claude** — orchestration + agents (`claude-opus-4-7`, `claude-sonnet-4-6`)

## Licence & responsabilité

Code éducatif. Ne pas utiliser pour prescription, synthèse commandée, ou
injection en cellule/animal/humain. Tout autre usage relève de votre
responsabilité.
