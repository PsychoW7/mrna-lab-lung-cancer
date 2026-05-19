"use client";

import { useEffect, useState } from "react";
import { checkApiKey, getApiKey, setApiKey } from "@/lib/api";

interface Props {
  onClose: () => void;
}

type CheckState =
  | { kind: "idle" }
  | { kind: "checking" }
  | { kind: "ok" }
  | { kind: "error"; msg: string };

export default function ApiKeySettings({ onClose }: Props) {
  const [value, setValue] = useState<string>("");
  const [reveal, setReveal] = useState(false);
  const [check, setCheck] = useState<CheckState>({ kind: "idle" });

  useEffect(() => {
    const existing = getApiKey();
    if (existing) setValue(existing);
  }, []);

  const save = () => {
    setApiKey(value.trim() || null);
    setCheck({ kind: "idle" });
  };

  const clear = () => {
    setApiKey(null);
    setValue("");
    setCheck({ kind: "idle" });
  };

  const verify = async () => {
    if (!value.trim()) return;
    setCheck({ kind: "checking" });
    try {
      const res = await checkApiKey(value.trim());
      if (res.valid) {
        // Sauvegarde automatique si valide
        setApiKey(value.trim());
        setCheck({ kind: "ok" });
      } else {
        setCheck({ kind: "error", msg: res.error || "Invalide" });
      }
    } catch (e) {
      setCheck({ kind: "error", msg: String(e) });
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-bg-base/85 backdrop-blur-sm flex items-center justify-center p-4 animate-fade-in"
      onClick={onClose}
    >
      <div
        className="card max-w-lg w-full p-6 space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h3 className="font-mono text-lg">Configuration API</h3>
          <button
            onClick={onClose}
            className="text-ink-muted hover:text-ink-primary text-2xl leading-none"
          >
            ×
          </button>
        </div>

        <p className="text-xs text-ink-muted leading-relaxed">
          Saisis ta clé Anthropic pour activer Claude. Sans clé, le pipeline
          tourne en mode <code className="text-accent-amber">stub</code> (valeurs
          par défaut + warning).
        </p>

        <div className="space-y-2">
          <label className="text-xs text-ink-muted font-mono">
            ANTHROPIC_API_KEY
          </label>
          <div className="flex gap-2">
            <input
              type={reveal ? "text" : "password"}
              value={value}
              onChange={(e) => {
                setValue(e.target.value);
                setCheck({ kind: "idle" });
              }}
              placeholder="sk-ant-…"
              className="flex-1 bg-bg-base/60 border border-bg-border rounded-md px-3 py-2 text-sm font-mono focus:outline-none focus:border-accent-bio"
              autoComplete="off"
              spellCheck={false}
            />
            <button
              onClick={() => setReveal((v) => !v)}
              className="px-3 py-2 text-xs bg-bg-subtle border border-bg-border rounded-md hover:border-ink-dim"
              title={reveal ? "Masquer" : "Afficher"}
            >
              {reveal ? "🙈" : "👁"}
            </button>
          </div>
          {check.kind === "checking" && (
            <p className="text-xs text-accent-bio">⏳ vérification en cours…</p>
          )}
          {check.kind === "ok" && (
            <p className="text-xs text-accent-bio">
              ✓ Clé valide — sauvegardée
            </p>
          )}
          {check.kind === "error" && (
            <p className="text-xs text-accent-coral">✗ {check.msg}</p>
          )}
        </div>

        <div className="flex gap-2 flex-wrap">
          <button
            onClick={verify}
            disabled={!value.trim() || check.kind === "checking"}
            className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Vérifier & sauvegarder
          </button>
          <button onClick={save} className="btn-secondary">
            Sauvegarder sans vérifier
          </button>
          {getApiKey() && (
            <button
              onClick={clear}
              className="btn-secondary text-accent-coral border-accent-coral/30"
            >
              Supprimer
            </button>
          )}
        </div>

        <div className="text-[11px] text-ink-dim border-t border-bg-border pt-3 leading-relaxed">
          <p>
            <strong className="text-accent-amber">Stockage :</strong> la clé est
            sauvegardée dans <code>localStorage</code> de ton navigateur
            uniquement. Elle est envoyée au backend dans le header HTTP
            <code className="mx-1">X-Anthropic-Api-Key</code> pour chaque
            requête. Le backend ne la persiste pas.
          </p>
          <p className="mt-2">
            <strong className="text-accent-amber">Sécurité :</strong>{" "}
            localStorage est lisible par tout script tournant sur cette origine.
            Utilise une clé dédiée révocable depuis ton dashboard Anthropic.
          </p>
        </div>
      </div>
    </div>
  );
}
