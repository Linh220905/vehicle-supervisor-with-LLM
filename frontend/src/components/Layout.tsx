import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { get } from "../api/client";
import type { Health, Role } from "../api/types";
import { useAuth } from "../auth/AuthContext";

type NavItem = { to: string; label: string; roles?: Role[] };
type NavGroup = { title: string; items: NavItem[] };

const NAV_GROUPS: NavGroup[] = [
  {
    title: "Giám sát",
    items: [
      { to: "/", label: "Điều khiển trực tiếp" },
      { to: "/map", label: "Bản đồ Đà Nẵng" },
    ],
  },
  {
    title: "Camera",
    items: [{ to: "/cameras", label: "Camera & ROI" }],
  },
  {
    title: "Đánh giá",
    items: [
      { to: "/runs", label: "Lần chạy" },
      { to: "/compare", label: "So sánh" },
      { to: "/scenarios", label: "Kịch bản" },
    ],
  },
  {
    title: "Quản trị",
    items: [
      { to: "/settings", label: "Cấu hình LLM", roles: ["admin", "supervisor", "operator"] },
      { to: "/users", label: "Người dùng", roles: ["admin"] },
    ],
  },
];

const ROLE_LABEL: Record<Role, string> = {
  admin: "Quản trị",
  supervisor: "Giám sát viên",
  operator: "Điều hành viên",
  viewer: "Người xem",
};

export default function Layout() {
  const { user, logout, can } = useAuth();
  const navigate = useNavigate();
  const fullBleed = useLocation().pathname === "/map"; // the map fills the whole content area
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<Health>("/health"), refetchInterval: 5000 });
  const groups = NAV_GROUPS
    .map((group) => ({ ...group, items: group.items.filter((item) => !item.roles || can(...item.roles)) }))
    .filter((group) => group.items.length > 0);
  const items = groups.flatMap((group) => group.items);
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-56 shrink-0 flex-col border-r border-slate-300 bg-white text-black md:flex">
        <div className="border-b border-slate-200 px-4 py-5">
          <div className="text-lg font-bold">SmartLight</div>
          <div className="text-xs">Điều khiển giao thông bằng LLM và camera</div>
        </div>
        <nav className="flex-1 space-y-4 overflow-y-auto px-2 py-3">
          {groups.map((group) => (
            <div key={group.title}>
              <div className="mb-1 px-3 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {group.title}
              </div>
              <div className="space-y-0.5">
                {group.items.map((item) => (
                  <NavLink key={item.to} to={item.to} end={item.to === "/"}
                    className={({ isActive }) =>
                      `block rounded-lg px-3 py-2 text-sm ${isActive ? "bg-slate-200 font-semibold" : "hover:bg-slate-100"}`}>
                    {item.label}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>
        <div className="border-t border-slate-200 px-4 py-3 text-xs">
          {health.data && (
            <div className="mb-2">
              Hệ thống: <b>{health.data.sim_mode === "real" ? "SUMO thật" : "Mô phỏng"}</b>
            </div>
          )}
          <div className="font-semibold">{user?.username}</div>
          <div>{user ? ROLE_LABEL[user.role] : ""}</div>
          <button className="mt-2 underline" onClick={logout}>Đăng xuất</button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-300 bg-white px-4 py-2 md:hidden">
          <span className="font-bold">SmartLight</span>
          <select className="input w-auto" value=""
            onChange={(e) => (e.target.value === "logout" ? logout() : e.target.value && navigate(e.target.value))}>
            <option value="">Menu</option>
            {items.map((item) => (
              <option key={item.to} value={item.to}>{item.label}</option>
            ))}
            <option value="logout">Đăng xuất ({user?.username})</option>
          </select>
        </header>
        <main className={fullBleed ? "w-full flex-1" : "mx-auto w-full max-w-[1500px] flex-1 p-4 md:p-6"}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
