import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Clock,
  ExternalLink,
  Info,
  ListOrdered,
  PlusCircle,
  Siren,
  TrafficCone,
  Wifi,
  WifiOff,
} from "lucide-react";
import { get } from "../api/client";
import type { Health, RunDetail, RunList } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { workspaceFor } from "../roles";
import AlertList from "../components/AlertList";
import CameraStream from "../components/CameraStream";
import DecisionFeed from "../components/DecisionFeed";
import IntersectionView from "../components/IntersectionView";
import OccupancyBars from "../components/OccupancyBars";
import PhaseChart from "../components/PhaseChart";
import RunControls from "../components/RunControls";
import SumoView from "../components/SumoView";
import { Card, Empty, ErrorText, SourceBadge, Stat, StatusBadge } from "../components/ui";
import { useRunSocket } from "../hooks/useRunSocket";
import { CONTROLLER_LABEL, OBS_LABEL, formatSimTime } from "../utils/format";

export default function DashboardPage() {
  const { user, can } = useAuth();
  const ws = user ? workspaceFor(user.role) : null;
  const canCreate = can("admin", "operator");
  const title = canCreate ? "Điều khiển trực tiếp" : "Giám sát trực tiếp";
  const notice = ws?.notice ? (
    <div className={`flex items-start gap-2 rounded-xl border px-4 py-2.5 text-xs ${ws.accent.banner}`} role="note">
      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <span>{ws.notice}</span>
    </div>
  ) : null;
  const [params, setParams] = useSearchParams();
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<Health>("/health"), refetchInterval: 3000 });
  const recent = useQuery({ queryKey: ["runs", "recent"], queryFn: () => get<RunList>("/runs?limit=20"), refetchInterval: 5000 });
  const runId = params.get("run") ?? health.data?.active_run_id ?? recent.data?.items[0]?.id ?? null;
  const run = useQuery({
    queryKey: ["run", runId],
    queryFn: () => get<RunDetail>(`/runs/${runId}`),
    enabled: Boolean(runId),
  });
  const live = useRunSocket(runId);
  const latest = live.decisions[0] ?? null;
  const phaseId = latest?.phase_id ?? live.state?.current_phase_id ?? null;
  const staticInfo = live.static;

  const emergencyCount = live.state?.emergency_vehicles.length ?? 0;
  const accidentCount = live.state?.accidents.filter((a) => a.inserted).length ?? 0;
  const failedSensors = Object.values(live.state?.detector_state ?? {}).filter((s) => s !== "Work").length;

  if (!runId && !recent.isLoading) {
    return (
      <div className="space-y-4">
        {notice}
        <Card title={title}>
          <Empty>
            Chưa có lần chạy nào.{" "}
            {canCreate && (
              <Link className="font-medium text-sky-600 underline hover:text-sky-500 dark:text-sky-400" to="/runs?new=1">
                Tạo lần chạy đầu tiên
              </Link>
            )}
          </Empty>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {notice}
      {/* Slim command header */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 dark:border-[#24324E] dark:bg-[#0F1629]">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-50">
              {title}
            </h1>
            <StatusBadge status={live.status ?? run.data?.status ?? null} />
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                live.connected
                  ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300"
                  : "bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400"
              }`}
            >
              {live.connected ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
              {live.connected ? "Trực tuyến" : "Mất kết nối"}
            </span>
          </div>
          {run.data && (
            <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-slate-500 dark:text-slate-400">
              <span className="font-mono text-slate-700 dark:text-slate-300">{run.data.scenario}</span>
              <span>•</span>
              <span>{CONTROLLER_LABEL[run.data.controller]}</span>
              <span>•</span>
              <span>{OBS_LABEL[run.data.observation_source]}</span>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            className="input w-64 text-xs sm:w-72"
            value={runId ?? ""}
            onChange={(e) => setParams({ run: e.target.value })}
          >
            {recent.data?.items.map((r) => (
              <option key={r.id} value={r.id}>
                {r.id} · {r.scenario} · {CONTROLLER_LABEL[r.controller]} · {r.status}
              </option>
            ))}
          </select>
          {runId && (
            <Link className="btn-secondary text-xs" to={`/runs/${runId}`}>
              <ExternalLink className="h-3.5 w-3.5" />
              Chi tiết
            </Link>
          )}
          {canCreate && ws && (
            <Link className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${ws.accent.button}`} to="/runs?new=1">
              <PlusCircle className="h-3.5 w-3.5" />
              Tạo lần chạy
            </Link>
          )}
        </div>
      </div>

      {live.error && <ErrorText error={`Lỗi: ${live.error}`} />}

      {/* KPI strip */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        <Stat
          label="Thời gian mô phỏng"
          value={formatSimTime(live.state?.sim_time)}
          icon={<Clock className="h-3.5 w-3.5" />}
        />
        <Stat
          label="Pha hiện tại"
          value={phaseId != null ? `Pha ${phaseId}` : "–"}
          sub={latest ? <SourceBadge source={latest.source} /> : null}
          icon={<TrafficCone className="h-3.5 w-3.5" />}
          tone={phaseId != null ? "info" : "default"}
        />
        <Stat
          label="Số quyết định"
          value={latest ? latest.step + 1 : 0}
          icon={<ListOrdered className="h-3.5 w-3.5" />}
        />
        <Stat
          label="Xe ưu tiên"
          value={emergencyCount}
          sub={live.state?.emergency_vehicles[0] ? `${live.state.emergency_vehicles[0].distance_to_junction_m} m` : "Không có"}
          icon={<Siren className="h-3.5 w-3.5" />}
          tone={emergencyCount > 0 ? "danger" : "default"}
        />
        <Stat
          label="Sự cố / cảm biến hỏng"
          value={`${accidentCount} / ${failedSensors}`}
          sub={accidentCount > 0 || failedSensors > 0 ? "Cần chú ý" : "Ổn định"}
          icon={<AlertTriangle className="h-3.5 w-3.5" />}
          tone={accidentCount > 0 || failedSensors > 0 ? "warning" : "default"}
        />
      </div>

      {staticInfo?.geometry && (
        <Card title="Mô phỏng SUMO (trực tiếp, từng giây)">
          <SumoView geometry={staticInfo.geometry} frames={live.frames} status={live.status} />
        </Card>
      )}

      {/* Main operational area */}
      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_360px]">
        <Card title="Sơ đồ nút giao">
          {staticInfo ? (
            <div className="flex justify-center">
              <IntersectionView staticInfo={staticInfo} state={live.state} phaseId={phaseId} />
            </div>
          ) : (
            <Empty>Đang chờ dữ liệu…</Empty>
          )}
          <div className="mt-3 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-emerald-500" /> Xanh
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-rose-500" /> Đỏ
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-sm border border-sky-400" /> Xe ưu tiên
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2 w-2 rounded-sm border border-dashed border-slate-400" /> Sự cố
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="font-mono font-bold">?</span> Thiếu dữ liệu
            </span>
          </div>
        </Card>

        <div className="space-y-4">
          {run.data?.camera_id && (
            <Card title="Camera trực tiếp">
              <CameraStream cameraId={run.data.camera_id} />
            </Card>
          )}
          <Card title="Độ chiếm dụng theo hướng">
            {staticInfo ? <OccupancyBars staticInfo={staticInfo} state={live.state} phaseId={phaseId} /> : <Empty>–</Empty>}
          </Card>
        </div>

        <div className="space-y-4">
          {can("admin", "supervisor", "operator") && runId && (
            <Card title="Điều khiển">
              <RunControls runId={runId} status={live.status} staticInfo={staticInfo} canOverride={can("admin", "operator")} />
            </Card>
          )}
          <Card title="Cảnh báo">
            <AlertList alerts={live.alerts} />
          </Card>
        </div>
      </div>

      {/* Decisions & pressure chart */}
      <div className="grid gap-4 xl:grid-cols-2">
        <Card
          title={
            <span className="inline-flex items-center gap-1.5">
              <Activity className="h-3.5 w-3.5 text-sky-500" />
              Quyết định & giải thích
            </span>
          }
        >
          <DecisionFeed decisions={live.decisions} />
        </Card>
        <Card title="Áp lực theo pha (tổng % chiếm dụng)">
          {staticInfo && live.history.length > 1 ? (
            <PhaseChart history={live.history} phaseMovements={staticInfo.phase_movements} height={300} />
          ) : (
            <Empty>Đang thu thập dữ liệu…</Empty>
          )}
        </Card>
      </div>

      {live.summary && (
        <Card title="Kết quả lần chạy">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
            <Stat label="Trạng thái" value={<StatusBadge status={live.summary.status} />} sub={live.summary.termination_reason} />
            <Stat label="Số bước" value={live.summary.steps} />
            <Stat label="Quyết định LLM" value={live.summary.llm_decisions} />
            <Stat label="Chuyển sang MP" value={live.summary.fallbacks} tone={live.summary.fallbacks > 0 ? "warning" : "default"} />
            <Stat label="Can thiệp" value={live.summary.overrides} />
          </div>
          <Link to={`/runs/${live.summary.run_id}`} className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-sky-600 hover:underline dark:text-sky-400">
            Xem chi tiết và chỉ số
            <ExternalLink className="h-3 w-3" />
          </Link>
        </Card>
      )}
    </div>
  );
}
