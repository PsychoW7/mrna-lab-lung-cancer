export const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const API_KEY_STORAGE = "mrna-lab.anthropic_api_key";

/** Lit la clé Anthropic depuis localStorage (mode SSR-safe). */
export function getApiKey(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(API_KEY_STORAGE);
}

export function setApiKey(key: string | null): void {
  if (typeof window === "undefined") return;
  if (!key) window.localStorage.removeItem(API_KEY_STORAGE);
  else window.localStorage.setItem(API_KEY_STORAGE, key);
  // Notifie les autres composants (header, etc.)
  window.dispatchEvent(new Event("mrna-lab:api-key-changed"));
}

function authHeaders(): Record<string, string> {
  const k = getApiKey();
  return k ? { "X-Anthropic-Api-Key": k } : {};
}

export async function checkApiKey(
  key: string,
): Promise<{ valid: boolean; error?: string }> {
  const res = await fetch(`${API_URL}/api/check-key`, {
    method: "POST",
    headers: { "X-Anthropic-Api-Key": key },
  });
  if (!res.ok) return { valid: false, error: `HTTP ${res.status}` };
  return res.json();
}

export interface PatientProfile {
  cancer_subtype: "NSCLC_adenocarcinoma" | "NSCLC_squamous" | "SCLC";
  stage: "I" | "II" | "III" | "IV";
  driver_mutations: string[];
  hla_type: string;
  tmb: number | null;
}

export interface DesignConstraints {
  max_cds_length: number;
  gc_content_target: [number, number];
  avoid_restriction_sites: string[];
  uridine_modification: "pseudoU" | "m1Psi" | "none";
}

export interface RunRequest {
  strategy:
    | "personalized_neoantigen"
    | "shared_TAA"
    | "tumor_suppressor_replacement"
    | "auto";
  patient_profile: PatientProfile;
  design_constraints: DesignConstraints;
  run_mode: "quick" | "deep";
  n_candidates: number;
}

export interface PipelineEvent {
  type: string;
  agent?: string | null;
  ts: number;
  data: Record<string, unknown>;
}

/** Lance un run en streaming SSE et yield chaque event. */
export async function* streamRun(
  req: RunRequest,
  signal?: AbortSignal,
): AsyncIterable<PipelineEvent> {
  const res = await fetch(`${API_URL}/api/run/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(req),
    signal,
  });
  if (!res.ok || !res.body) {
    throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE events séparés par \n\n
    let idx;
    while ((idx = buffer.indexOf("\n\n")) !== -1) {
      const chunk = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);

      const dataLines = chunk
        .split("\n")
        .filter((l) => l.startsWith("data:"))
        .map((l) => l.slice(5).trim());
      const dataStr = dataLines.join("\n");
      if (!dataStr) continue;
      try {
        const ev = JSON.parse(dataStr) as PipelineEvent;
        yield ev;
      } catch {
        // chunk partiel — ignore
      }
    }
  }
}

export async function getStatus(): Promise<Record<string, unknown>> {
  const res = await fetch(`${API_URL}/api/status`, {
    headers: { ...authHeaders() },
  });
  return res.json();
}
