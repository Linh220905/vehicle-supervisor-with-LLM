import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import type { Role, UserOut } from "../api/types";
import App from "../App";
import { countByRole } from "../pages/AdminHomePage";
import { ROUTE_ROLES, WORKSPACES, canOpen, homeTarget } from "../roles";

const ROLES: Role[] = ["admin", "supervisor", "operator", "viewer"];

const auth = vi.hoisted(() => ({ role: "viewer" as string }));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => {
    const user = { id: "u1", username: `user_${auth.role}`, role: auth.role, is_active: true, created_at: "" };
    return { user, loading: false, login: vi.fn(), logout: vi.fn(), can: (...roles: string[]) => roles.includes(auth.role) };
  },
}));

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {}))); // API calls stay pending
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderAt(role: Role, path: string) {
  auth.role = role;
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const nav = () => screen.getByRole("navigation");

describe("role workspaces", () => {
  it("only lists pages the role may open", () => {
    for (const role of ROLES) {
      for (const item of WORKSPACES[role].groups.flatMap((g) => g.items)) {
        expect(canOpen(role, item.to), `${role} → ${item.to}`).toBe(true);
      }
      const quick = WORKSPACES[role].quickAction;
      if (quick) expect(canOpen(role, quick.to)).toBe(true);
    }
  });

  it("guards admin-only and control pages", () => {
    expect(ROUTE_ROLES["/users"]).toEqual(["admin"]);
    expect(canOpen("viewer", "/cameras")).toBe(true); // read-only: the page hides add/ROI/start controls
    expect(canOpen("viewer", "/scenarios")).toBe(false);
    expect(canOpen("viewer", "/settings")).toBe(false);
    expect(canOpen("supervisor", "/cameras")).toBe(true);
    expect(canOpen("supervisor", "/scenarios")).toBe(false);
    expect(canOpen("operator", "/runs?new=1")).toBe(true);
  });

  it("sends each role to its own home and keeps old ?run= links working", () => {
    expect(homeTarget("admin", "")).toBe("/overview");
    expect(homeTarget("operator", "")).toBe("/monitor");
    expect(homeTarget("viewer", "")).toBe("/monitor");
    expect(homeTarget("admin", "?run=run_1")).toBe("/monitor?run=run_1");
  });

  it("counts active users per role", () => {
    const u = (role: Role, is_active = true) => ({ id: role, username: role, role, is_active, created_at: "" }) as UserOut;
    expect(countByRole([u("admin"), u("viewer"), u("viewer"), u("operator", false)])).toEqual({
      byRole: { admin: 1, supervisor: 0, operator: 0, viewer: 2 },
      inactive: 1,
    });
  });
});

describe("layout per role", () => {
  it("admin lands on the system overview with user management", () => {
    const { container } = renderAt("admin", "/");
    expect(container.querySelector("[data-role='admin']")).not.toBeNull();
    expect(screen.getByRole("heading", { name: "Tổng quan hệ thống" })).toBeInTheDocument();
    expect(nav()).toHaveTextContent("Người dùng");
    expect(nav()).toHaveTextContent("Camera & ROI");
  });

  it("operator gets the control centre and a create-run shortcut", () => {
    renderAt("operator", "/scenarios");
    expect(screen.getAllByText("Trung tâm điều khiển").length).toBeGreaterThan(0);
    expect(screen.getAllByRole("link", { name: "Tạo lần chạy" })[0]).toHaveAttribute("href", "/runs?new=1");
    expect(nav()).toHaveTextContent("Kịch bản sự kiện");
    expect(nav()).not.toHaveTextContent("Người dùng");
  });

  it("supervisor sees monitoring pages but no scenarios or users", () => {
    renderAt("supervisor", "/compare");
    expect(screen.getAllByText("Bàn giám sát").length).toBeGreaterThan(0);
    expect(nav()).toHaveTextContent("Camera");
    expect(nav()).not.toHaveTextContent("Kịch bản");
    expect(nav()).not.toHaveTextContent("Người dùng");
  });

  it("viewer gets a read-only menu and is blocked from control pages", () => {
    renderAt("viewer", "/scenarios");
    expect(screen.getAllByText("Màn hình theo dõi").length).toBeGreaterThan(0);
    expect(screen.getByText("Bạn không có quyền xem trang này.")).toBeInTheDocument();
    expect(nav()).toHaveTextContent("Lịch sử lần chạy");
    expect(nav()).toHaveTextContent("Camera (chỉ xem)");
    for (const hidden of ["Camera & ROI", "Kịch bản", "Cấu hình LLM", "Người dùng"]) {
      expect(nav()).not.toHaveTextContent(hidden);
    }
    expect(screen.queryByRole("link", { name: "Tạo lần chạy" })).toBeNull();
  });

  it("viewer cannot open the admin overview", () => {
    renderAt("viewer", "/overview");
    expect(screen.getByText("Bạn không có quyền xem trang này.")).toBeInTheDocument();
  });
});
