"use client";

export default function DisclaimerBanner() {
  return (
    <div className="bg-accent-amber/10 border-b border-accent-amber/30 text-accent-amber px-4 py-2 text-xs text-center font-medium">
      ⚠️ Simulation éducative. Les séquences générées ne sont pas validées
      biologiquement. — Sources : NCBI E-utilities, UniProt, Ensembl, IEDB,
      ViennaRNA, MHCflurry.
    </div>
  );
}
