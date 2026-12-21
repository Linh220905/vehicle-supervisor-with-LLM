import type { Decision } from "../api/types";
import { formatSimTime } from "../utils/format";
import { Empty, SourceBadge } from "./ui";

export function DecisionItem({ decision }: { decision: Decision }) {
  const differsFromMp = decision.mp_phase_id != null && !decision.matches_mp;
  return (
    <li className="py-2.5">
      <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400">
        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
          #{decision.step}
        </span>
        <span className="font-mono tabular-nums">{formatSimTime(decision.sim_time)}</span>
        <SourceBadge source={decision.source} />
        <span className="font-semibold text-slate-900 dark:text-slate-100">
          Pha {decision.phase_id}
        </span>
        {decision.mp_phase_id != null && (
          <span
            className={`rounded px-1.5 py-0.5 font-medium ${
              differsFromMp
                ? "bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300"
                : "text-slate-500 dark:text-slate-400"
            }`}
          >
            {decision.matches_mp ? "= MP" : `khác MP (${decision.mp_phase_id})`}
          </span>
        )}
        {decision.llm_latency_ms > 0 && (
          <span className="ml-auto font-mono tabular-nums text-slate-400 dark:text-slate-500">
            {(decision.llm_latency_ms / 1000).toFixed(1)}s
          </span>
        )}
      </div>
      <p className="mt-1 text-[13px] leading-relaxed text-slate-700 dark:text-slate-300">
        {decision.explanation}
      </p>
      {decision.tool_calls.length > 0 && (
        <div className="mt-1.5 flex flex-wrap gap-1">
          {decision.tool_calls.map((call, i) => (
            <span
              key={i}
              className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${
                call.success
                  ? "border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-300"
                  : "border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300"
              }`}
            >
              {call.name}{call.success ? "" : " (lỗi)"}
            </span>
          ))}
        </div>
      )}
      {decision.override && (
        <p className="mt-1 text-xs font-medium text-rose-600 dark:text-rose-400">
          Can thiệp bởi {decision.override.user_id}, còn {decision.override.remaining_steps} bước
        </p>
      )}
    </li>
  );
}

export default function DecisionFeed({ decisions, limit = 30 }: { decisions: Decision[]; limit?: number }) {
  if (decisions.length === 0) return <Empty>Chưa có quyết định nào.</Empty>;
  return (
    <ul className="max-h-[380px] divide-y divide-slate-100 overflow-y-auto pr-1 dark:divide-slate-800/70">
      {decisions.slice(0, limit).map((d) => (
        <DecisionItem key={d.step} decision={d} />
      ))}
    </ul>
  );
}
