import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import { Link, Navigate, Route, Routes } from "react-router-dom";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import UploadPage from "./pages/UploadPage";
import QueryPage from "./pages/QueryPage";
import NotFoundPage from "./pages/NotFoundPage";

function App() {
  const auth = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    auth.logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">DataSentinel</div>
        <nav>
          <Link to="/">Home</Link>
          {!auth.authenticated && <Link to="/login">Login</Link>}
          {!auth.authenticated && <Link to="/register">Register</Link>}
          <Link to="/upload">Upload</Link>
          <Link to="/query">Query</Link>
          {auth.authenticated && (
            <button type="button" className="nav-button" onClick={handleLogout}>
              Logout
            </button>
          )}
          <Link to="/login">Login</Link>
          <Link to="/register">Register</Link>
          <Link to="/upload">Upload</Link>
          <Link to="/query">Query</Link>
        </nav>
      </header>

      <main className="app-main">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/query" element={<QueryPage />} />
          <Route path="/404" element={<NotFoundPage />} />
          <Route path="*" element={<Navigate to="/404" replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
