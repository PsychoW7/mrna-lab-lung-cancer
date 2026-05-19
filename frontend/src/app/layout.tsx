import type { Metadata } from "next";
import "./globals.css";
import ApiKeyButton from "@/components/ApiKeyButton";
import DisclaimerBanner from "@/components/DisclaimerBanner";
import Link from "next/link";

export const metadata: Metadata = {
  title: "mRNA Lab — Lung Cancer Edition",
  description:
    "Pipeline éducatif simulé de conception d'ARNm thérapeutique pour le cancer du poumon. PAS un outil clinique.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="fr">
      <body className="antialiased">
        <DisclaimerBanner />
        <header className="border-b border-bg-border bg-bg-card/40 backdrop-blur sticky top-0 z-40">
          <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
            <Link href="/" className="flex items-center gap-3 group">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-accent-bio to-accent-plasma flex items-center justify-center font-mono font-bold text-bg-base text-sm">
                m
              </div>
              <span className="font-mono font-semibold tracking-tight group-hover:text-accent-bio transition-colors">
                mRNA<span className="text-accent-bio">/</span>Lab
              </span>
              <span className="text-xs text-ink-dim ml-2 hidden sm:block">
                Lung Cancer Edition
              </span>
            </Link>
            <nav className="flex items-center gap-2 text-sm">
              <Link
                href="/design"
                className="px-3 py-1.5 rounded-md hover:bg-bg-subtle transition-colors text-ink-muted hover:text-ink-primary"
              >
                Design
              </Link>
              <Link
                href="/about"
                className="px-3 py-1.5 rounded-md hover:bg-bg-subtle transition-colors text-ink-muted hover:text-ink-primary"
              >
                About
              </Link>
              <ApiKeyButton />
            </nav>
          </div>
        </header>
        <main className="max-w-7xl mx-auto px-6 py-8">{children}</main>
        <footer className="border-t border-bg-border mt-16 py-6 text-center text-xs text-ink-dim">
          <p>
            mRNA Lab — Projet éducatif. Sources : NCBI, UniProt, ViennaRNA,
            MHCflurry, IEDB. Aucun usage clinique.
          </p>
        </footer>
      </body>
    </html>
  );
}
