import type { ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { Role } from "./api/types";
import { useAuth } from "./auth/AuthContext";
import Layout from "./components/Layout";
import { Empty } from "./components/ui";
import AdminHomePage from "./pages/AdminHomePage";
import AuditLogsPage from "./pages/AuditLogsPage";
import CamerasPage from "./pages/CamerasPage";
import ComparePage from "./pages/ComparePage";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import MapPage from "./pages/MapPage";
import RunDetailPage from "./pages/RunDetailPage";
import RunsPage from "./pages/RunsPage";
import ScenariosPage from "./pages/ScenariosPage";
import SettingsPage from "./pages/SettingsPage";
import UsersPage from "./pages/UsersPage";
import { ROUTE_ROLES, homeTarget } from "./roles";

function RequireAuth({ children, roles }: { children: ReactNode; roles?: Role[] }) {
  const { user, loading, can } = useAuth();
  const location = useLocation();
  if (loading) return <Empty>Đang tải…</Empty>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  if (roles && !can(...roles)) return <Empty>Bạn không có quyền xem trang này.</Empty>;
  return <>{children}</>;
}

/** `/` opens the home page of the signed-in role. */
function RoleHome() {
  const { user } = useAuth();
  const { search } = useLocation();
  if (!user) return null;
  return <Navigate to={homeTarget(user.role, search)} replace />;
}

const guarded = (path: string, page: ReactNode) => <RequireAuth roles={ROUTE_ROLES[path]}>{page}</RequireAuth>;

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<RoleHome />} />
        <Route path="overview" element={guarded("/overview", <AdminHomePage />)} />
        <Route path="monitor" element={<DashboardPage />} />
        <Route path="map" element={<MapPage />} />
        <Route path="runs" element={<RunsPage />} />
        <Route path="runs/:runId" element={<RunDetailPage />} />
        <Route path="compare" element={<ComparePage />} />
        <Route path="cameras" element={guarded("/cameras", <CamerasPage />)} />
        <Route path="scenarios" element={guarded("/scenarios", <ScenariosPage />)} />
        <Route path="settings" element={guarded("/settings", <SettingsPage />)} />
        <Route path="users" element={guarded("/users", <UsersPage />)} />
        <Route path="audit" element={guarded("/audit", <AuditLogsPage />)} />
        <Route path="*" element={<Empty>Không tìm thấy trang.</Empty>} />
      </Route>
    </Routes>
  );
}
