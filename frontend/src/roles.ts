/**
 * One workspace per role: title, accent colour, home page and menu.
 * The backend still enforces permissions; this file only decides what each role sees.
 */
import {
  Activity,
  BarChart3,
  Camera,
  Cpu,
  Eye,
  LayoutDashboard,
  ListChecks,
  MapPin,
  PlaySquare,
  PlusCircle,
  Radar,
  ScanEye,
  ShieldCheck,
  UserPlus,
  Users,
  type LucideIcon,
} from "lucide-react";
import type { Role } from "./api/types";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export interface Accent {
  /** workspace title text */
  text: string;
  /** role chip and active menu item */
  chip: string;
  /** primary quick-action button */
  button: string;
  /** informational banner (read-only notice) */
  banner: string;
}

export interface Workspace {
  role: Role;
  roleLabel: string;
  title: string;
  tagline: string;
  home: string;
  groups: NavGroup[];
  quickAction?: NavItem;
  /** shown above the live monitor for roles with limited control */
  notice?: string;
  accent: Accent;
}

/** Roles allowed on each guarded route. Routes not listed are open to every signed-in user. */
export const ROUTE_ROLES: Record<string, Role[]> = {
  "/overview": ["admin"],
  "/users": ["admin"],
  "/settings": ["admin", "supervisor", "operator"],
  "/cameras": ["admin", "supervisor", "operator", "viewer"],
  "/scenarios": ["admin", "operator"],
  "/audit": ["admin", "supervisor"],
};

/** Same sky-blue palette as the original Control Center for every role. */
const ACCENT: Accent = {
  text: "text-slate-500 dark:text-slate-400",
  chip: "bg-sky-50 text-sky-700 ring-1 ring-sky-200 dark:bg-sky-500/15 dark:text-sky-300 dark:ring-sky-500/30",
  button: "border border-sky-600 bg-sky-600 text-white hover:bg-sky-500 dark:border-sky-500/80",
  banner: "border-sky-200 bg-sky-50 text-sky-800 dark:border-sky-500/30 dark:bg-sky-500/10 dark:text-sky-200",
};

const MONITOR: NavItem = { to: "/monitor", label: "Giám sát trực tiếp", icon: Activity };
const MAP: NavItem = { to: "/map", label: "Bản đồ Đà Nẵng", icon: MapPin };
const RUNS: NavItem = { to: "/runs", label: "Lần chạy", icon: PlaySquare };
const COMPARE: NavItem = { to: "/compare", label: "So sánh", icon: BarChart3 };
const AUDIT: NavItem = { to: "/audit", label: "Nhật ký hệ thống", icon: ShieldCheck };

export const WORKSPACES: Record<Role, Workspace> = {
  admin: {
    role: "admin",
    roleLabel: "Quản trị",
    title: "Quản trị hệ thống",
    tagline: "Người dùng, hạ tầng camera và cấu hình",
    home: "/overview",
    groups: [
      {
        label: "Hệ thống",
        items: [
          { to: "/overview", label: "Tổng quan", icon: LayoutDashboard },
          { to: "/users", label: "Người dùng", icon: Users },
          { to: "/settings", label: "Cấu hình LLM", icon: Cpu },
          AUDIT,
        ],
      },
      {
        label: "Hạ tầng",
        items: [
          { to: "/cameras", label: "Camera & ROI", icon: Camera },
          { ...MAP, label: "Địa điểm (bản đồ)" },
          { to: "/scenarios", label: "Kịch bản", icon: ListChecks },
        ],
      },
      { label: "Giám sát", items: [MONITOR, RUNS, COMPARE] },
    ],
    quickAction: { to: "/users", label: "Thêm người dùng", icon: UserPlus },
    accent: ACCENT,
  },
  operator: {
    role: "operator",
    roleLabel: "Điều hành viên",
    title: "Trung tâm điều khiển",
    tagline: "Chạy mô phỏng, can thiệp pha, tạo sự kiện",
    home: "/monitor",
    groups: [
      {
        label: "Điều khiển",
        items: [{ ...MONITOR, label: "Giám sát & điều khiển" }, RUNS, MAP],
      },
      {
        label: "Chuẩn bị",
        items: [
          { to: "/scenarios", label: "Kịch bản sự kiện", icon: ListChecks },
          { to: "/cameras", label: "Camera (xem trước)", icon: Camera },
        ],
      },
      {
        label: "Tham khảo",
        items: [COMPARE, { to: "/settings", label: "Cấu hình LLM", icon: Cpu }],
      },
    ],
    quickAction: { to: "/runs?new=1", label: "Tạo lần chạy", icon: PlusCircle },
    accent: ACCENT,
  },
  supervisor: {
    role: "supervisor",
    roleLabel: "Giám sát viên",
    title: "Bàn giám sát",
    tagline: "Theo dõi, tạm dừng hoặc dừng lần chạy khi cần",
    home: "/monitor",
    groups: [
      { label: "Giám sát", items: [MONITOR, MAP, { to: "/cameras", label: "Camera", icon: Camera }] },
      { label: "Đánh giá", items: [RUNS, COMPARE] },
      { label: "Tham khảo", items: [{ to: "/settings", label: "Cấu hình LLM", icon: Cpu }, AUDIT] },
    ],
    notice: "Giám sát viên được tạm dừng, tiếp tục, dừng lần chạy và hủy can thiệp; không tạo lần chạy và không ép pha.",
    accent: ACCENT,
  },
  viewer: {
    role: "viewer",
    roleLabel: "Người xem",
    title: "Màn hình theo dõi",
    tagline: "Xem giám sát, lịch sử và báo cáo",
    home: "/monitor",
    groups: [
      { label: "Theo dõi", items: [MONITOR, MAP, { to: "/cameras", label: "Camera (chỉ xem)", icon: Camera }] },
      {
        label: "Báo cáo",
        items: [
          { ...RUNS, label: "Lịch sử lần chạy" },
          { ...COMPARE, label: "So sánh & xuất báo cáo" },
        ],
      },
    ],
    notice: "Chế độ chỉ xem: bạn theo dõi được lần chạy, xem lịch sử và xuất báo cáo, nhưng không điều khiển được hệ thống.",
    accent: ACCENT,
  },
};

export const ROLE_ICON: Record<Role, LucideIcon> = {
  admin: ShieldCheck,
  operator: Radar,
  supervisor: ScanEye,
  viewer: Eye,
};

export function workspaceFor(role: Role): Workspace {
  return WORKSPACES[role];
}

/** True when `role` may open `path` (query string ignored). */
export function canOpen(role: Role, path: string): boolean {
  const allowed = ROUTE_ROLES[path.split("?")[0]];
  return !allowed || allowed.includes(role);
}

/** Where `/` sends a signed-in user: old `/?run=…` links go to the monitor, otherwise the role's home. */
export function homeTarget(role: Role, search: string): string {
  if (new URLSearchParams(search).has("run")) return `/monitor${search}`;
  return workspaceFor(role).home;
}
