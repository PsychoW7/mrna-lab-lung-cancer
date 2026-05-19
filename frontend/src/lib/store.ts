import { create } from "zustand";
import type {
  PipelineEvent,
  RunRequest,
} from "./api";

export type AgentStatus = "idle" | "running" | "done" | "error";

interface AgentState {
  status: AgentStatus;
  startedAt?: number;
  finishedAt?: number;
  output?: Record<string, unknown>;
  error?: string;
}

interface RunState {
  request: RunRequest | null;
  setRequest: (r: RunRequest) => void;

  events: PipelineEvent[];
  agents: Record<string, AgentState>;
  finalResult: Record<string, unknown> | null;
  runId: string | null;
  isRunning: boolean;

  reset: () => void;
  startRun: () => void;
  pushEvent: (ev: PipelineEvent) => void;
  endRun: () => void;
}

const AGENT_NAMES = [
  "target_selector",
  "antigen_designer",
  "cds_designer",
  "utr_designer",
  "structural_analyst",
  "critic",
];

const initialAgents = () =>
  Object.fromEntries(
    AGENT_NAMES.map((n) => [n, { status: "idle" as AgentStatus }]),
  );

export const useRunStore = create<RunState>((set, get) => ({
  request: null,
  setRequest: (r) => set({ request: r }),

  events: [],
  agents: initialAgents(),
  finalResult: null,
  runId: null,
  isRunning: false,

  reset: () =>
    set({
      events: [],
      agents: initialAgents(),
      finalResult: null,
      runId: null,
      isRunning: false,
    }),

  startRun: () => set({ isRunning: true }),

  pushEvent: (ev) => {
    const events = [...get().events, ev];
    const agents = { ...get().agents };
    let runId = get().runId;
    let finalResult = get().finalResult;

    if (ev.type === "run_start") {
      runId = (ev.data as { run_id?: string }).run_id || null;
    } else if (ev.type === "agent_start" && ev.agent && agents[ev.agent]) {
      agents[ev.agent] = { status: "running", startedAt: ev.ts };
    } else if (ev.type === "agent_done" && ev.agent && agents[ev.agent]) {
      agents[ev.agent] = {
        status: "done",
        startedAt: agents[ev.agent].startedAt,
        finishedAt: ev.ts,
        output: (ev.data as { output?: Record<string, unknown> }).output,
      };
    } else if (ev.type === "agent_error" && ev.agent && agents[ev.agent]) {
      agents[ev.agent] = {
        status: "error",
        startedAt: agents[ev.agent].startedAt,
        finishedAt: ev.ts,
        error: (ev.data as { error?: string }).error,
      };
    } else if (ev.type === "final") {
      finalResult = (ev.data as { output?: Record<string, unknown> }).output || null;
    }

    set({ events, agents, runId, finalResult });
  },

  endRun: () => set({ isRunning: false }),
}));
