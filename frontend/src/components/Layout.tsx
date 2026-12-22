import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BarChart3,
  Camera,
  Cpu,
  ListChecks,
  LogOut,
  MapPin,
  Moon,
  PlaySquare,
  ShieldCheck,
  Sun,
  Users,
  type LucideIcon,
} from "lucide-react";
import { get } from "../api/client";
import type { Health, Role } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { useTheme } from "../theme/ThemeContext";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  group: "ops" | "camera" | "analysis" | "admin";
  roles?: Role[];
}

const NAV: NavItem[] = [
  { to: "/", label: "Điều khiển trực tiếp", icon: Activity, group: "ops" },
  { to: "/map", label: "Bản đồ Đà Nẵng", icon: MapPin, group: "ops" },
  { to: "/cameras", label: "Camera & ROI", icon: Camera, group: "camera" },
  { to: "/runs", label: "Lần chạy", icon: PlaySquare, group: "analysis" },
  { to: "/compare", label: "So sánh", icon: BarChart3, group: "analysis" },
  { to: "/scenarios", label: "Kịch bản", icon: ListChecks, group: "analysis" },
  { to: "/settings", label: "Cấu hình LLM", icon: Cpu, group: "admin", roles: ["admin", "supervisor", "operator"] },
  { to: "/users", label: "Người dùng", icon: Users, group: "admin", roles: ["admin"] },
  { to: "/audit", label: "Nhật ký hệ thống", icon: ShieldCheck, group: "admin", roles: ["admin", "supervisor"] },
];

const GROUP_LABEL: Record<NavItem["group"], string> = {
  ops: "Giám sát",
  camera: "Camera",
  analysis: "Đánh giá",
  admin: "Quản trị",
};

const ROLE_LABEL: Record<Role, string> = {
  admin: "Quản trị",
  supervisor: "Giám sát viên",
  operator: "Điều hành viên",
  viewer: "Người xem",
};

export default function Layout() {
  const { user, logout, can } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const fullBleed = useLocation().pathname === "/map";
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<Health>("/health"), refetchInterval: 5000 });
  const items = NAV.filter((item) => !item.roles || can(...item.roles));
  const groups: NavItem["group"][] = ["ops", "camera", "analysis", "admin"];
  return (
    <div className="flex min-h-screen bg-[#F4F6FA] text-slate-900 dark:bg-[#090E1A] dark:text-slate-100">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-[#24324E] dark:bg-[#0F1629] md:flex">
        <div className="flex items-center gap-2.5 border-b border-slate-200 px-4 py-4 dark:border-[#24324E]">
          <img
            src="/assets/brand-mark.jpg"
            alt="SmartLight"
            className="h-9 w-9 shrink-0 rounded-lg border border-slate-200 object-cover dark:border-white/10"
          />
          <div className="min-w-0">
            <div className="truncate text-sm font-semibold tracking-tight text-slate-900 dark:text-slate-50">
              SmartLight
            </div>
            <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
              Control Center
            </div>
          </div>
        </div>
        <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-3">
          {groups.map((group) => {
            const groupItems = items.filter((item) => item.group === group);
            if (!groupItems.length) return null;
            return (
              <div key={group}>
                <div className="mb-1 px-2.5 text-[11px] font-medium text-slate-400 dark:text-slate-500">
                  {GROUP_LABEL[group]}
                </div>
                <div className="space-y-0.5">
                  {groupItems.map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        end={item.to === "/"}
                        className={({ isActive }) =>
                          `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13px] transition-colors ${
                            isActive
                              ? "bg-sky-50 font-medium text-sky-700 ring-1 ring-sky-200 dark:bg-sky-500/15 dark:text-sky-300 dark:ring-sky-500/30"
                              : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100"
                          }`
                        }
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        <span className="truncate">{item.label}</span>
                      </NavLink>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </nav>

        <div className="space-y-2.5 border-t border-slate-200 p-3 dark:border-[#24324E]">
          {health.data && (
            <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] dark:border-[#24324E] dark:bg-[#090E1A]/80">
              <span className="text-slate-500 dark:text-slate-400">Hệ thống</span>
              <span className="inline-flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    health.data.sim_mode === "real" ? "bg-emerald-500 animate-pulse" : "bg-sky-400"
                  }`}
                />
                {health.data.sim_mode === "real" ? "SUMO thật" : "Mô phỏng"}
              </span>
            </div>
          )}

          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="truncate text-xs font-semibold text-slate-900 dark:text-slate-100">
                {user?.username}
              </div>
              <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                {user ? ROLE_LABEL[user.role] : ""}
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={toggleTheme}
                title={theme === "dark" ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"}
                aria-label={theme === "dark" ? "Chuyển sang nền sáng" : "Chuyển sang nền tối"}
                className="rounded-lg border border-slate-200 p-1.5 text-slate-600 transition hover:bg-slate-100 hover:text-slate-900 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100"
              >
                {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
              </button>
              <button
                type="button"
                onClick={logout}
                title="Đăng xuất"
                aria-label="Đăng xuất"
                className="rounded-lg border border-slate-200 p-1.5 text-slate-600 transition hover:border-rose-300 hover:bg-rose-50 hover:text-rose-600 dark:border-slate-700 dark:text-slate-400 dark:hover:border-rose-500/40 dark:hover:bg-rose-500/15 dark:hover:text-rose-300"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between gap-2 border-b border-slate-200 bg-white px-4 py-2 dark:border-slate-800 dark:bg-[#0F172A] md:hidden">
          <div className="flex items-center gap-2">
            <img
              src="/assets/brand-mark.jpg"
              alt="SmartLight"
              className="h-6 w-6 rounded-md border border-slate-200 object-cover dark:border-white/10"
            />
            <span className="text-sm font-semibold">SmartLight</span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Đổi giao diện"
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 dark:border-slate-700 dark:text-slate-300"
            >
              {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            </button>
            <select
              className="input w-auto py-1 text-xs"
              value=""
              onChange={(e) => (e.target.value === "logout" ? logout() : e.target.value && navigate(e.target.value))}
            >
              <option value="">Menu</option>
              {items.map((item) => (
                <option key={item.to} value={item.to}>{item.label}</option>
              ))}
              <option value="logout">Đăng xuất ({user?.username})</option>
            </select>
          </div>
        </header>
        <main className={fullBleed ? "w-full flex-1" : "mx-auto w-full max-w-[1520px] flex-1 p-4 md:p-5"}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
