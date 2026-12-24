import type { IntersectionState, RunStatic } from "../api/types";
import { movementLabel, occupancyColor } from "../utils/format";

export default function OccupancyBars({ staticInfo, state, phaseId }: {
  staticInfo: RunStatic;
  state: IntersectionState | null;
  phaseId: number | null;
}) {
  const served = new Set(phaseId == null ? [] : staticInfo.phase_movements[String(phaseId)] ?? []);
  const camera = state?.camera;
  // Camera-only runs never read the loop detectors: a movement the camera cannot see is unknown, not "SUMO".
  const cameraOnly = state?.occupancy_source === "camera";
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
        <span>
          Nguồn:{" "}
          <b className="font-medium text-slate-700 dark:text-slate-200">
            {state?.occupancy_source === "camera"
              ? "Camera"
              : camera && camera.status !== "offline"
                ? "Camera + SUMO (fused)"
                : "Cảm biến vòng từ"}
          </b>
        </span>
        {camera && (
          <span>
            Camera:{" "}
            <b className="font-medium text-slate-700 dark:text-slate-200">{camera.status}</b>
          </span>
        )}
      </div>
      <div className="space-y-1.5">
        {staticInfo.movements.map((movement) => {
          const value = state?.occupancy[movement] ?? null;
          const failed = state?.detector_state[movement] === "Not Work";
          const isGreen = served.has(movement);
          const cam = camera && camera.status !== "offline" ? camera.movements?.[movement] : undefined;
          const fromCam = Boolean(cam && cam.occupancy_est != null);
          return (
            <div key={movement} className="grid grid-cols-[138px_1fr_68px] items-center gap-2 text-xs">
              <span
                className={`flex items-center gap-1.5 truncate ${
                  isGreen
                    ? "font-semibold text-emerald-700 dark:text-emerald-300"
                    : "text-slate-600 dark:text-slate-300"
                }`}
                title={movement}
              >
                <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${isGreen ? "bg-emerald-500" : "bg-slate-400/50"}`} />
                <span className="truncate">{movementLabel(movement)}</span>
                {camera && (
                  <span
                    className={`shrink-0 rounded px-1 py-0.5 text-[9px] font-semibold leading-none ${
                      fromCam
                        ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300"
                        : cameraOnly
                          ? "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300"
                          : "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-300"
                    }`}
                    title={fromCam ? "Ước lượng từ camera" : cameraOnly ? "Camera không đọc được hướng này" : "Cảm biến SUMO"}
                  >
                    {fromCam ? "CAM" : cameraOnly ? "không có" : "SUMO"}
                  </span>
                )}
              </span>
              <div className="h-2 overflow-hidden rounded-full bg-slate-200/80 dark:bg-slate-800">
                <div
                  className="h-full rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, value ?? 0)}%`, background: occupancyColor(value) }}
                />
              </div>
            <span className="text-right font-mono tabular-nums text-slate-700 dark:text-slate-200">
              {value == null ? (failed ? <span className="text-rose-500">hỏng</span> : "–") : `${value.toFixed(1)}%`}
              {cam && state?.occupancy_source !== "camera" ? (
                <span className="block text-[10px] text-slate-400 dark:text-slate-500">{cam.vehicle_count} xe</span>
              ) : null}
            </span>
          </div>
        );
      })}
      </div>
      {camera && (
        <p className="pt-1 text-[10px] text-slate-500 dark:text-slate-400">
          Chú giải: <b>CAM</b> = độ đông ước lượng từ camera; <b>SUMO</b> = cảm biến mô phỏng khép kín
          {cameraOnly ? <>; <b>không có</b> = camera không đọc được hướng này (chế độ chỉ dùng camera)</> : null}.
        </p>
      )}
    </div>
  );
}
