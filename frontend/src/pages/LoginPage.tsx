import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await auth.login({ email, password });
      navigate("/upload");
    } catch (err) {
      setError("Login failed. Please verify your email and password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="page-card">
      <h1>Login</h1>
      <form className="form-card" onSubmit={handleSubmit}>
        <label className="form-field">
          <span>Email</span>
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            autoComplete="email"
          />
        </label>

        <label className="form-field">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoComplete="current-password"
          />
        </label>

        {error && <p className="error-message">{error}</p>}

        <button type="submit" className="primary-button" disabled={loading}>
          {loading ? "Logging in..." : "Login"}
        </button>
      </form>
      <p>
        Don&apos;t have an account? <Link to="/register">Register here</Link>.
      </p>
export default function LoginPage() {
  return (
    <section className="page-card">
      <h1>Login</h1>
      <p>Login page is scaffolded. The next step is to add the form and connect to <code>/auth/login</code>.</p>
    </section>
  );
}
