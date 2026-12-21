import type { ControllerType, DecisionSource, ObservationSource, RunStatus } from "../api/types";

export const STATUS_LABEL: Record<RunStatus, string> = {
  queued: "Đang chờ",
  running: "Đang chạy",
  paused: "Tạm dừng",
  stopping: "Đang dừng",
  finished: "Hoàn tất",
  stopped: "Đã dừng",
  failed: "Lỗi",
};

export const STATUS_COLOR: Record<RunStatus, string> = {
  queued: "border border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
  running: "border border-emerald-300 bg-emerald-50 text-emerald-700 dark:border-emerald-500/40 dark:bg-emerald-500/15 dark:text-emerald-300",
  paused: "border border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-300",
  stopping: "border border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-300",
  finished: "border border-sky-300 bg-sky-50 text-sky-700 dark:border-sky-500/40 dark:bg-sky-500/15 dark:text-sky-300",
  stopped: "border border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
  failed: "border border-rose-300 bg-rose-50 text-rose-700 dark:border-rose-500/40 dark:bg-rose-500/15 dark:text-rose-300",
};

export const STATUS_DOT: Record<RunStatus, string> = {
  queued: "bg-slate-400",
  running: "bg-emerald-500 animate-pulse",
  paused: "bg-amber-500",
  stopping: "bg-amber-500 animate-pulse",
  finished: "bg-sky-500",
  stopped: "bg-slate-400",
  failed: "bg-rose-500",
};

export const CONTROLLER_LABEL: Record<ControllerType, string> = {
  llm: "LLM (LA-Light)",
  maxpressure: "Max-Pressure",
  fixtime: "Đèn cố định",
  manual: "Thủ công",
};

export const OBS_LABEL: Record<ObservationSource, string> = {
  detector: "Cảm biến vòng từ",
  camera: "Camera",
  fused: "Cảm biến + camera",
};

export const SOURCE_LABEL: Record<DecisionSource, string> = {
  llm: "LLM",
  traditional_fallback: "LLM lỗi, dùng MP",
  maxpressure: "Max-Pressure",
  fixtime: "Cố định",
  manual: "Thủ công",
  manual_override: "Can thiệp",
};

export const SOURCE_COLOR: Record<DecisionSource, string> = {
  llm: "border border-violet-300 bg-violet-50 text-violet-700 dark:border-violet-500/40 dark:bg-violet-500/15 dark:text-violet-300",
  traditional_fallback: "border border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-300",
  maxpressure: "border border-sky-300 bg-sky-50 text-sky-700 dark:border-sky-500/40 dark:bg-sky-500/15 dark:text-sky-300",
  fixtime: "border border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
  manual: "border border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
  manual_override: "border border-rose-300 bg-rose-50 text-rose-700 dark:border-rose-500/40 dark:bg-rose-500/15 dark:text-rose-300",
};

const TURN: Record<string, string> = { l: "rẽ trái", s: "đi thẳng", r: "rẽ phải" };

/** "E0--s" -> { edge: "E0", turn: "s" } */
export function splitMovement(movement: string): { edge: string; turn: string } {
  const index = movement.lastIndexOf("--");
  return { edge: movement.slice(0, index), turn: movement.slice(index + 2) };
}

export function movementLabel(movement: string): string {
  const { edge, turn } = splitMovement(movement);
  return `${edge} ${TURN[turn] ?? turn}`;
}

export function formatSimTime(seconds: number | null | undefined): string {
  if (seconds == null) return "–";
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "–";
  return new Date(iso).toLocaleString("vi-VN", { dateStyle: "short", timeStyle: "short" });
}

export function fmt(value: number | null | undefined, digits = 1, suffix = ""): string {
  return value == null ? "–" : `${value.toFixed(digits)}${suffix}`;
}

/** Semantic muted emerald -> lime -> amber -> crimson for occupancy fills. */
export function occupancyColor(value: number | null | undefined): string {
  if (value == null) return "#475569";
  if (value < 15) return "#10b981";
  if (value < 35) return "#84cc16";
  if (value < 60) return "#f59e0b";
  return "#ef4444";
}

export function phaseSums(phaseMovements: Record<string, string[]>, occupancy: Record<string, number | null>) {
  return Object.fromEntries(
    Object.entries(phaseMovements).map(([phase, movements]) => [
      phase,
      Math.round(movements.reduce((sum, m) => sum + (occupancy[m] ?? 0), 0) * 10) / 10,
    ]),
  );
}
