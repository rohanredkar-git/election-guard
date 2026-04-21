import { useState } from "react";
import { ShieldAlert } from "lucide-react";
import { useNavigate, Navigate } from "react-router";
import axios from "axios";

const API_BASE = "http://localhost:5000";

const LoginPage = () => {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  if (localStorage.getItem("token")) {
    return <Navigate to="/" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
      const res = await axios.post(`${API_BASE}${endpoint}`, { username, password });
      const token = res.data.token;
      localStorage.setItem("token", token);
      navigate("/");
    } catch (err) {
      const msg = err.response?.data || (mode === "login" ? "Invalid credentials" : "Registration failed");
      setError(typeof msg === "string" ? msg : "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-card__header">
          <ShieldAlert size={28} color="#3b82f6" />
          <h1 className="login-card__title">ElectionGuard</h1>
        </div>

        <div className="login-card__tabs">
          <button
            className={`login-card__tab${mode === "login" ? " login-card__tab--active" : ""}`}
            onClick={() => { setMode("login"); setError(null); }}
            type="button"
            data-testid="login-tab"
          >
            Login
          </button>
          <button
            className={`login-card__tab${mode === "register" ? " login-card__tab--active" : ""}`}
            onClick={() => { setMode("register"); setError(null); }}
            type="button"
            data-testid="register-tab"
          >
            Register
          </button>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="login-form__group">
            <label className="login-form__label" htmlFor="username">Username</label>
            <input
              id="username"
              className="login-form__input"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
            />
          </div>
          <div className="login-form__group">
            <label className="login-form__label" htmlFor="password">Password</label>
            <input
              id="password"
              className="login-form__input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
            />
          </div>

          {error && <p className="login-form__error">{error}</p>}

          <button
            className="login-form__submit"
            type="submit"
            disabled={loading}
            data-testid="login-submit"
          >
            {loading ? "Please wait..." : mode === "login" ? "Login" : "Create account"}
          </button>
        </form>

        <p className="login-card__switch">
          {mode === "login" ? "Don't have an account?" : "Already have an account?"}{" "}
          <button className="login-card__switch-btn" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }} type="button">
            {mode === "login" ? "Register" : "Login"}
          </button>
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
