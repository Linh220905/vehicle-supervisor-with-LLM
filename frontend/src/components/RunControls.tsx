import { useState } from "react";
import { Pause, Play, RotateCcw, ShieldAlert, Square } from "lucide-react";
import { del, errorMessage, post } from "../api/client";
import type { RunStatic, RunStatus } from "../api/types";
import { movementLabel } from "../utils/format";
import { ErrorText } from "./ui";

export default function RunControls({ runId, status, staticInfo, canOverride = true }: {
  runId: string;
  status: RunStatus | null;
  staticInfo: RunStatic | null;
  canOverride?: boolean;
}) {
  const [phase, setPhase] = useState(0);
  const [hold, setHold] = useState(3);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const active = status === "running" || status === "paused";

  const act = async (fn: () => Promise<unknown>, done?: string) => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await fn();
      if (done) setNotice(done);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {status === "paused" ? (
          <button className="btn-primary flex-1" disabled={busy} onClick={() => act(() => post(`/runs/${runId}/resume`))}>
            <Play className="h-3.5 w-3.5" />
            Tiếp tục
          </button>
        ) : (
          <button className="btn-secondary flex-1" disabled={busy || status !== "running"} onClick={() => act(() => post(`/runs/${runId}/pause`))}>
            <Pause className="h-3.5 w-3.5" />
            Tạm dừng
          </button>
        )}
        <button
          className="btn-danger flex-1"
          disabled={busy || !active}
          onClick={() => window.confirm("Dừng lần chạy này?") && act(() => post(`/runs/${runId}/stop`))}
        >
          <Square className="h-3.5 w-3.5" />
          Dừng
        </button>
      </div>

      {staticInfo && (
        <div className="rounded-lg border border-rose-200 bg-rose-50/60 p-3 dark:border-rose-500/25 dark:bg-rose-500/10">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-rose-700 dark:text-rose-300">
            <ShieldAlert className="h-3.5 w-3.5" />
            Can thiệp thủ công
          </div>
          <div className="grid grid-cols-[1fr_76px] gap-2">
            <select className="input text-xs" value={phase} onChange={(e) => setPhase(Number(e.target.value))} disabled={!active}>
              {Object.entries(staticInfo.phase_movements).map(([id, movements]) => (
                <option key={id} value={id}>
                  Pha {id}: {movements.map(movementLabel).join(", ")}
                </option>
              ))}
            </select>
            <input
              className="input font-mono text-xs tabular-nums"
              type="number"
              min={1}
              max={100}
              value={hold}
              disabled={!active}
              onChange={(e) => setHold(Math.max(1, Math.min(100, Number(e.target.value) || 1)))}
              title="Số bước giữ"
            />
          </div>
          <div className="mt-2 flex gap-2">
            {canOverride && (
              <button
                className="btn-danger flex-1 text-xs"
                disabled={busy || !active}
                onClick={() =>
                  act(() => post(`/runs/${runId}/override`, { phase_id: phase, hold_steps: hold }), `Đã ép pha ${phase} trong ${hold} bước`)
                }
              >
                Ép pha
              </button>
            )}
            <button
              className="btn-secondary flex-1 text-xs"
              disabled={busy || !active}
              onClick={() => act(() => del(`/runs/${runId}/override`), "Đã hủy can thiệp")}
            >
              <RotateCcw className="h-3 w-3" />
              Hủy
            </button>
          </div>
          <p className="mt-2 text-[11px] text-slate-500 dark:text-slate-400">
            Mỗi bước ~5s mô phỏng. Mọi thao tác đều được ghi nhật ký.
          </p>
        </div>
      )}
      {notice && (
        <p className="rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
          {notice}
        </p>
      )}
      <ErrorText error={error} />
    </div>
  );
}
