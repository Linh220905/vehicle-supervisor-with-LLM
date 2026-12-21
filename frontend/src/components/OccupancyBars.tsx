import type { IntersectionState, RunStatic } from "../api/types";
import { movementLabel, occupancyColor } from "../utils/format";

export default function OccupancyBars({ staticInfo, state, phaseId }: {
  staticInfo: RunStatic;
  state: IntersectionState | null;
  phaseId: number | null;
}) {
  const served = new Set(phaseId == null ? [] : staticInfo.phase_movements[String(phaseId)] ?? []);
  const camera = state?.camera;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs text-black">
        <span>
          Nguồn: <b>{state?.occupancy_source === "camera" ? "camera" : camera && camera.status !== "offline" ? "camera + SUMO (fused)" : "cảm biến SUMO"}</b>
        </span>
        {camera && (
          <span>
            Camera: <b>{camera.status}</b>
          </span>
        )}
      </div>
      {staticInfo.movements.map((movement) => {
        const value = state?.occupancy[movement] ?? null;
        const failed = state?.detector_state[movement] === "Not Work";
        const cam = camera && camera.status !== "offline" ? camera.movements?.[movement] : undefined;
        const fromCam = Boolean(cam && cam.occupancy_est != null);
        return (
          <div key={movement} className="grid grid-cols-[120px_1fr_76px] items-center gap-2 text-xs">
            <span className="flex items-center gap-1 truncate" title={movement}>
              <span className={`truncate ${served.has(movement) ? "font-bold underline" : ""}`}>
                {movementLabel(movement)}
              </span>
              {camera && (
                <span className={`shrink-0 rounded px-1 py-0.5 text-[9px] font-semibold leading-none ${fromCam ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700"}`}>
                  {fromCam ? "CAM" : "SUMO"}
                </span>
              )}
            </span>
            <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
              <div className="h-full rounded-full transition-all duration-500"
                style={{ width: `${Math.min(100, value ?? 0)}%`, background: occupancyColor(value) }} />
            </div>
            <span className="text-right tabular-nums text-black">
              {value == null ? (failed ? "hỏng" : "–") : `${value.toFixed(1)}%`}
              {cam && state?.occupancy_source !== "camera" ? (
                <span className="block text-[10px] text-black">{cam.vehicle_count} xe</span>
              ) : null}
            </span>
          </div>
        );
      })}
    </div>
  );
}
