import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Activity,
  Camera,
  ChevronRight,
  Cpu,
  ListChecks,
  MapPin,
  PlaySquare,
  Server,
  Users,
  type LucideIcon,
} from "lucide-react";
import { get } from "../api/client";
import type { CameraOut, Health, LLMProfileOut, LocationOut, Role, RunList, UserOut } from "../api/types";
import { Card, Empty, Stat, StatusBadge } from "../components/ui";
import { ROLE_ICON, WORKSPACES } from "../roles";
import { CONTROLLER_LABEL, formatDate } from "../utils/format";

const ROLE_ORDER: Role[] = ["admin", "supervisor", "operator", "viewer"];

const SHORTCUTS: { to: string; label: string; hint: string; icon: LucideIcon }[] = [
  { to: "/users", label: "Người dùng", hint: "Tạo tài khoản, đổi vai trò, khóa", icon: Users },
  { to: "/cameras", label: "Camera & ROI", hint: "Kết nối camera, vẽ vùng đếm", icon: Camera },
  { to: "/map", label: "Địa điểm", hint: "Ghim nút giao lên bản đồ", icon: MapPin },
  { to: "/settings", label: "Cấu hình LLM", hint: "Model, API key, kiểm tra kết nối", icon: Cpu },
  { to: "/scenarios", label: "Kịch bản", hint: "Sự kiện xe ưu tiên, tai nạn", icon: ListChecks },
  { to: "/monitor", label: "Giám sát trực tiếp", hint: "Xem và can thiệp lần chạy", icon: Activity },
];

/** Counts users per role; inactive accounts are counted separately. */
export function countByRole(users: UserOut[]): { byRole: Record<Role, number>; inactive: number } {
  const byRole: Record<Role, number> = { admin: 0, supervisor: 0, operator: 0, viewer: 0 };
  let inactive = 0;
  for (const u of users) {
    if (u.is_active) byRole[u.role] += 1;
    else inactive += 1;
  }
  return { byRole, inactive };
}

export default function AdminHomePage() {
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<Health>("/health"), refetchInterval: 5000 });
  const users = useQuery({ queryKey: ["users"], queryFn: () => get<UserOut[]>("/users") });
  const cameras = useQuery({ queryKey: ["cameras"], queryFn: () => get<CameraOut[]>("/cameras"), refetchInterval: 10000 });
  const locations = useQuery({ queryKey: ["locations"], queryFn: () => get<LocationOut[]>("/locations") });
  const profiles = useQuery({ queryKey: ["llm-profiles"], queryFn: () => get<LLMProfileOut[]>("/llm-profiles") });
  const runs = useQuery({ queryKey: ["runs", "overview"], queryFn: () => get<RunList>("/runs?limit=8"), refetchInterval: 5000 });

  const roleCounts = users.data ? countByRole(users.data) : null;
  const activeUsers = roleCounts ? ROLE_ORDER.reduce((n, r) => n + roleCounts.byRole[r], 0) : null;
  const camerasOn = cameras.data?.filter((c) => c.preview_running).length ?? 0;
  const locationsWithCamera = locations.data?.filter((l) => l.camera_id).length ?? 0;
  const activeRun = health.data?.active_run_id ?? null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 dark:border-[#24324E] dark:bg-[#0F1629]">
        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-50">Tổng quan hệ thống</h1>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            Tình trạng tài khoản, hạ tầng camera và các lần chạy gần đây.
          </p>
        </div>
        {activeRun && (
          <Link className="btn-secondary text-xs" to={`/monitor?run=${activeRun}`}>
            <Activity className="h-3.5 w-3.5" />
            Đang chạy: {activeRun}
          </Link>
        )}
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Stat
          label="Người dùng hoạt động"
          value={activeUsers ?? "–"}
          sub={roleCounts?.inactive ? `${roleCounts.inactive} tài khoản bị khóa` : "Không có tài khoản bị khóa"}
          icon={<Users className="h-3.5 w-3.5" />}
        />
        <Stat
          label="Camera"
          value={cameras.data?.length ?? "–"}
          sub={`${camerasOn} đang bật xem trước`}
          icon={<Camera className="h-3.5 w-3.5" />}
          tone={camerasOn > 0 ? "info" : "default"}
        />
        <Stat
          label="Địa điểm"
          value={locations.data?.length ?? "–"}
          sub={`${locationsWithCamera} có gắn camera`}
          icon={<MapPin className="h-3.5 w-3.5" />}
        />
        <Stat
          label="Cấu hình LLM"
          value={profiles.data?.length ?? "–"}
          sub={profiles.data && profiles.data.length === 0 ? "Cần thêm để chạy LLM" : "Sẵn sàng"}
          icon={<Cpu className="h-3.5 w-3.5" />}
          tone={profiles.data && profiles.data.length === 0 ? "warning" : "default"}
        />
        <Stat
          label="Tổng lần chạy"
          value={runs.data?.total ?? "–"}
          sub={activeRun ? "Có lần chạy đang hoạt động" : "Không có lần chạy nào đang hoạt động"}
          icon={<PlaySquare className="h-3.5 w-3.5" />}
          tone={activeRun ? "success" : "default"}
        />
        <Stat
          label="Chế độ"
          value={health.data ? (health.data.sim_mode === "real" ? "SUMO" : "Mô phỏng") : "–"}
          sub={health.data ? `Phiên bản ${health.data.version}` : undefined}
          icon={<Server className="h-3.5 w-3.5" />}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Card
          title="Lần chạy gần đây"
          actions={<Link className="text-xs font-medium text-sky-600 hover:underline dark:text-sky-300" to="/runs">Xem tất cả</Link>}
        >
          {runs.data?.items.length ? (
            <div className="overflow-x-auto">
              <table className="table">
                <thead>
                  <tr><th>Mã</th><th>Kịch bản</th><th>Bộ điều khiển</th><th>Trạng thái</th><th>Tạo lúc</th></tr>
                </thead>
                <tbody>
                  {runs.data.items.map((r) => (
                    <tr key={r.id}>
                      <td><Link className="font-mono text-xs underline" to={`/runs/${r.id}`}>{r.id}</Link></td>
                      <td className="font-mono text-xs">{r.scenario}</td>
                      <td>{CONTROLLER_LABEL[r.controller]}</td>
                      <td><StatusBadge status={r.status} /></td>
                      <td className="text-xs">{formatDate(r.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>{runs.isLoading ? "Đang tải…" : "Chưa có lần chạy nào."}</Empty>
          )}
        </Card>

        <div className="space-y-4">
          <Card
            title="Tài khoản theo vai trò"
            actions={<Link className="text-xs font-medium text-sky-600 hover:underline dark:text-sky-300" to="/users">Quản lý</Link>}
          >
            <ul className="space-y-2">
              {ROLE_ORDER.map((role) => {
                const ws = WORKSPACES[role];
                const Icon = ROLE_ICON[role];
                return (
                  <li key={role} className="flex items-center justify-between gap-2">
                    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold ${ws.accent.chip}`}>
                      <Icon className="h-3 w-3" />
                      {ws.roleLabel}
                    </span>
                    <span className="text-[11px] text-slate-500 dark:text-slate-400">{ws.title}</span>
                    <span className="font-mono text-sm font-semibold tabular-nums" data-testid={`count-${role}`}>
                      {roleCounts ? roleCounts.byRole[role] : "–"}
                    </span>
                  </li>
                );
              })}
            </ul>
          </Card>

          <Card title="Lối tắt quản trị">
            <ul className="divide-y divide-slate-100 dark:divide-[#24324E]/80">
              {SHORTCUTS.map((s) => (
                <li key={s.to}>
                  <Link to={s.to} className="flex items-center gap-3 py-2 text-sm hover:text-sky-600 dark:hover:text-sky-300">
                    <s.icon className="h-4 w-4 shrink-0 text-slate-400" />
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium">{s.label}</span>
                      <span className="block text-[11px] text-slate-500 dark:text-slate-400">{s.hint}</span>
                    </span>
                    <ChevronRight className="h-4 w-4 shrink-0 text-slate-300" />
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
