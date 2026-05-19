"use client";

import { useEffect, useState } from "react";
import ApiKeySettings from "./ApiKeySettings";
import { getApiKey } from "@/lib/api";

export default function ApiKeyButton() {
  const [open, setOpen] = useState(false);
  const [hasKey, setHasKey] = useState(false);

  useEffect(() => {
    const sync = () => setHasKey(!!getApiKey());
    sync();
    window.addEventListener("mrna-lab:api-key-changed", sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener("mrna-lab:api-key-changed", sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  return (
    <>
      <button
        onClick={() => setOpen(true)}
        className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-mono border transition-colors ${
          hasKey
            ? "bg-accent-bio/10 border-accent-bio/40 text-accent-bio hover:bg-accent-bio/20"
            : "bg-accent-amber/10 border-accent-amber/40 text-accent-amber hover:bg-accent-amber/20"
        }`}
        title={hasKey ? "Clé Anthropic configurée" : "Configurer Anthropic"}
      >
        <span
          className={`w-1.5 h-1.5 rounded-full ${
            hasKey ? "bg-accent-bio" : "bg-accent-amber animate-pulse"
          }`}
        />
        {hasKey ? "API ok" : "API non configurée"}
      </button>
      {open && <ApiKeySettings onClose={() => setOpen(false)} />}
    </>
  );
}
