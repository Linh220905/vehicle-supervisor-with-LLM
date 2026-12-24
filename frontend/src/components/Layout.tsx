import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { LogOut, Moon, Sun } from "lucide-react";
import { get } from "../api/client";
import type { Health } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { ROLE_ICON, workspaceFor } from "../roles";
import { useTheme } from "../theme/ThemeContext";

const INACTIVE_NAV =
  "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100";

export default function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const fullBleed = useLocation().pathname === "/map";
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<Health>("/health"), refetchInterval: 5000 });
  if (!user) return null;

  const ws = workspaceFor(user.role);
  const RoleIcon = ROLE_ICON[user.role];
  const items = ws.groups.flatMap((g) => g.items);

  return (
    <div
      data-role={user.role}
      className="flex min-h-screen bg-[#F4F6FA] text-slate-900 dark:bg-[#090E1A] dark:text-slate-100"
    >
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
            <div className={`truncate text-[11px] ${ws.accent.text}`}>{ws.title}</div>
          </div>
        </div>

        <div className="space-y-2.5 border-b border-slate-200 px-3 py-3 dark:border-[#24324E]">
          <div className="flex items-center gap-2">
            <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold ${ws.accent.chip}`}>
              <RoleIcon className="h-3 w-3" />
              {ws.roleLabel}
            </span>
          </div>
          <p className="text-[11px] leading-snug text-slate-500 dark:text-slate-400">{ws.tagline}</p>
          {ws.quickAction && (
            <Link
              to={ws.quickAction.to}
              className={`flex items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold transition-colors ${ws.accent.button}`}
            >
              <ws.quickAction.icon className="h-3.5 w-3.5" />
              {ws.quickAction.label}
            </Link>
          )}
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-3" aria-label={ws.title}>
          {ws.groups.map((group) => (
            <div key={group.label}>
              <div className="mb-1 px-2.5 text-[11px] font-medium text-slate-400 dark:text-slate-500">{group.label}</div>
              <div className="space-y-0.5">
                {group.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13px] transition-colors ${
                        isActive ? `font-medium ${ws.accent.chip}` : INACTIVE_NAV
                      }`
                    }
                  >
                    <item.icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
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
              <div className="truncate text-xs font-semibold text-slate-900 dark:text-slate-100">{user.username}</div>
              <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">{ws.roleLabel}</div>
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
          <div className="flex min-w-0 items-center gap-2">
            <img
              src="/assets/brand-mark.jpg"
              alt="SmartLight"
              className="h-6 w-6 rounded-md border border-slate-200 object-cover dark:border-white/10"
            />
            <div className="min-w-0 leading-tight">
              <div className="text-sm font-semibold">SmartLight</div>
              <div className={`truncate text-[10px] font-medium ${ws.accent.text}`}>{ws.title}</div>
            </div>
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
              aria-label="Menu"
              onChange={(e) => (e.target.value === "logout" ? logout() : e.target.value && navigate(e.target.value))}
            >
              <option value="">Menu</option>
              {ws.quickAction && <option value={ws.quickAction.to}>+ {ws.quickAction.label}</option>}
              {items.map((item) => (
                <option key={item.to} value={item.to}>{item.label}</option>
              ))}
              <option value="logout">Đăng xuất ({user.username})</option>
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
