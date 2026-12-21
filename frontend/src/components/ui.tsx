import type { ReactNode } from "react";
import type { DecisionSource, RunStatus } from "../api/types";
import { SOURCE_COLOR, SOURCE_LABEL, STATUS_COLOR, STATUS_DOT, STATUS_LABEL } from "../utils/format";

export function Card({ title, actions, children, className = "" }: {
  title?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`card p-4 ${className}`}>
      {(title || actions) && (
        <div className="mb-3 flex items-center justify-between gap-2 border-b border-slate-100 pb-2.5 dark:border-[#24324E]/80">
          {title && <h2 className="card-title">{title}</h2>}
          {actions && <div className="flex items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function StatusBadge({ status }: { status: RunStatus | null }) {
  if (!status) return null;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ${STATUS_COLOR[status]}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${STATUS_DOT[status]}`} />
      {STATUS_LABEL[status]}
    </span>
  );
}

export function SourceBadge({ source }: { source: DecisionSource }) {
  return (
    <span className={`inline-flex items-center rounded px-1.5 py-0.5 text-[11px] font-medium ${SOURCE_COLOR[source]}`}>
      {SOURCE_LABEL[source]}
    </span>
  );
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: ReactNode }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-slate-500 dark:text-slate-400">{hint}</span>}
    </label>
  );
}

export function ErrorText({ error }: { error: string | null | undefined }) {
  if (!error) return null;
  return (
    <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
      {error}
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="py-6 text-center text-sm text-slate-500 dark:text-slate-400">{children}</p>;
}

export type StatTone = "default" | "info" | "success" | "warning" | "danger";

const STAT_TONE: Record<StatTone, string> = {
  default: "border-slate-200/90 bg-white dark:border-[#24324E] dark:bg-[#0F1629]",
  info: "border-sky-200 bg-sky-50/70 dark:border-sky-500/35 dark:bg-sky-500/10",
  success: "border-emerald-200 bg-emerald-50/70 dark:border-emerald-500/35 dark:bg-emerald-500/10",
  warning: "border-amber-200 bg-amber-50/70 dark:border-amber-500/35 dark:bg-amber-500/10",
  danger: "border-rose-200 bg-rose-50/70 dark:border-rose-500/35 dark:bg-rose-500/10",
};

export function Stat({
  label,
  value,
  sub,
  icon,
  tone = "default",
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  icon?: ReactNode;
  tone?: StatTone;
}) {
  return (
    <div className={`rounded-xl border px-3.5 py-2.5 transition-colors ${STAT_TONE[tone]}`}>
      <div className="flex items-center justify-between gap-2">
        <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">{label}</div>
        {icon && <div className="text-slate-400 dark:text-slate-500">{icon}</div>}
      </div>
      <div className="mt-1 font-mono text-lg font-semibold tabular-nums tracking-tight text-slate-900 dark:text-slate-50">
        {value}
      </div>
      {sub && <div className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">{sub}</div>}
    </div>
  );
}
