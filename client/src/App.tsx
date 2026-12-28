import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ToastProvider } from "./components/ui/ToastProvider";
import { AuthProvider, homePathForRole, useAuth } from "./lib/auth";
import { AdminDashboard } from "./pages/AdminDashboard";
import { BuildingsPage } from "./pages/BuildingsPage";
import { LoginPage } from "./pages/LoginPage";
import { ManagerDashboard } from "./pages/ManagerDashboard";
import { PlatformDashboard } from "./pages/PlatformDashboard";
import { ResidentDashboard } from "./pages/ResidentDashboard";
import { ResidentNotificationsPage } from "./pages/ResidentNotificationsPage";
import { ResidentsPage } from "./pages/ResidentsPage";
import { SecurityDashboard } from "./pages/SecurityDashboard";
import { SecurityInsidePage } from "./pages/SecurityInsidePage";
import { SecurityOverduePage } from "./pages/SecurityOverduePage";
import { SecurityStaffPage } from "./pages/SecurityStaffPage";
import { SecurityVerifyPage } from "./pages/SecurityVerifyPage";
import type { Role } from "./lib/api";

function RequireAuth({
  roles,
  children,
}: {
  roles?: Role[];
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-6 text-muted">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={homePathForRole(user.role)} replace />;
  }
  return children;
}

function AppRoutes() {
  const { user } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/platform"
        element={
          <RequireAuth roles={["PLATFORM_SUPER_ADMIN"]}>
            <AppShell
              title="Platform"
              navItems={[{ to: "/platform", label: "Organisations" }]}
            />
          </RequireAuth>
        }
      >
        <Route index element={<PlatformDashboard />} />
      </Route>
      <Route
        path="/admin"
        element={
          <RequireAuth roles={["ADMIN"]}>
            <AppShell
              title="Organisation admin"
              navItems={[
                { to: "/admin", label: "Dashboard" },
                { to: "/admin/buildings", label: "Buildings" },
                { to: "/admin/residents", label: "Residents" },
                { to: "/admin/security", label: "Security" },
              ]}
            />
          </RequireAuth>
        }
      >
        <Route index element={<AdminDashboard />} />
        <Route path="buildings" element={<BuildingsPage />} />
        <Route path="residents" element={<ResidentsPage />} />
        <Route path="security" element={<SecurityStaffPage />} />
      </Route>
      <Route
        path="/manager"
        element={
          <RequireAuth roles={["BUILDING_MANAGER"]}>
            <AppShell
              title="Building manager"
              navItems={[
                { to: "/manager", label: "Dashboard" },
                { to: "/manager/buildings", label: "Buildings" },
                { to: "/manager/residents", label: "Residents" },
                { to: "/manager/security", label: "Security" },
              ]}
            />
          </RequireAuth>
        }
      >
        <Route index element={<ManagerDashboard />} />
        <Route path="buildings" element={<BuildingsPage />} />
        <Route path="residents" element={<ResidentsPage />} />
        <Route path="security" element={<SecurityStaffPage />} />
      </Route>
      <Route
        path="/resident"
        element={
          <RequireAuth roles={["RESIDENT"]}>
            <AppShell
              title="Resident portal"
              navItems={[
                { to: "/resident", label: "Dashboard" },
                { to: "/resident/invitations", label: "Invitations" },
                { to: "/resident/notifications", label: "Notifications" },
              ]}
            />
          </RequireAuth>
        }
      >
        <Route index element={<ResidentDashboard />} />
        <Route path="invitations" element={<ResidentDashboard />} />
        <Route path="notifications" element={<ResidentNotificationsPage />} />
      </Route>
      <Route
        path="/security"
        element={
          <RequireAuth roles={["SECURITY"]}>
            <AppShell
              title="Security desk"
              navItems={[
                { to: "/security", label: "Verify code" },
                { to: "/security/overview", label: "Overview" },
                { to: "/security/inside", label: "Inside" },
                { to: "/security/overdue", label: "Overdue" },
              ]}
            />
          </RequireAuth>
        }
      >
        <Route index element={<SecurityVerifyPage />} />
        <Route path="verify" element={<SecurityVerifyPage />} />
        <Route path="overview" element={<SecurityDashboard />} />
        <Route path="inside" element={<SecurityInsidePage />} />
        <Route path="overdue" element={<SecurityOverduePage />} />
      </Route>
      <Route
        path="/"
        element={
          user ? (
            <Navigate to={homePathForRole(user.role)} replace />
          ) : (
            <Navigate to="/login" replace />
          )
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <AppRoutes />
      </ToastProvider>
    </AuthProvider>
  );
}
