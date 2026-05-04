import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import UploadPage from "./pages/UploadPage";
import QueryPage from "./pages/QueryPage";
import AuditLogPage from "./pages/AuditLogPage";
import NotFoundPage from "./pages/NotFoundPage";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/AuthContext";
import { IconGrid, IconUpload, IconChat, IconLogout, IconShield, IconFile } from "./components/Icons";

function Sidebar() {
  const { logout } = useAuth();
  const location = useLocation();

  const isActive = (path: string) => location.pathname === path;

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <IconShield size={22} color="#10b981" />
        <span>DataSentinel</span>
      </div>

      <nav className="sidebar-nav">
        <p className="sidebar-section-label">Menu</p>
        <Link to="/" className={`nav-item ${isActive("/") ? "active" : ""}`}>
          <IconGrid size={17} className="nav-icon" /> Dashboard
        </Link>
        <Link to="/upload" className={`nav-item ${isActive("/upload") ? "active" : ""}`}>
          <IconUpload size={17} className="nav-icon" /> Upload Dataset
        </Link>
        <Link to="/query" className={`nav-item ${isActive("/query") ? "active" : ""}`}>
          <IconChat size={17} className="nav-icon" /> Ask Your Data
        </Link>
        <Link to="/audit-log" className={`nav-item ${isActive("/audit-log") ? "active" : ""}`}>
          <IconFile size={17} className="nav-icon" /> Audit Log
        </Link>
      </nav>

      <div className="sidebar-footer">
        <button className="nav-item" onClick={logout} style={{ color: "#ef4444" }}>
          <IconLogout size={17} color="#ef4444" className="nav-icon" /> Log Out
        </button>
      </div>
    </aside>
  );
}

function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">{children}</main>
    </div>
  );
}

function App() {
  const { isAuthenticated } = useAuth();

  return (
    <Routes>
      {/* Auth routes — no sidebar */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* App routes — with sidebar */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout><HomePage /></AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/upload"
        element={
          <ProtectedRoute>
            <AppLayout><UploadPage /></AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/query"
        element={
          <ProtectedRoute>
            <AppLayout><QueryPage /></AppLayout>
          </ProtectedRoute>
        }
      />
      <Route
        path="/audit-log"
        element={
          <ProtectedRoute>
            <AppLayout><AuditLogPage /></AppLayout>
          </ProtectedRoute>
        }
      />
      <Route path="/404" element={<NotFoundPage />} />
      <Route path="*" element={<Navigate to={isAuthenticated ? "/" : "/login"} replace />} />
    </Routes>
  );
}

export default App;
