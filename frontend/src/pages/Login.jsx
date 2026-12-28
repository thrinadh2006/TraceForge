import { useState } from "react";

import {
  Link,
  Navigate,
  useLocation,
  useNavigate,
} from "react-router-dom";

import { useAuth } from "../context/AuthContext";


function Login() {
  const navigate = useNavigate();

  const location = useLocation();
  const registrationMessage = location.state?.message;

  const { login, isAuthenticated, loading } = useAuth();

  const [email, setEmail] = useState("");

  const [password, setPassword] = useState("");

  const [error, setError] = useState("");

  const [submitting, setSubmitting] = useState(false);


  if (loading) {
    return (
      <div className="auth-loading">
        Checking authentication...
      </div>
    );
  }


  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }


  async function handleSubmit(event) {
    event.preventDefault();

    setError("");

    setSubmitting(true);

    try {
      await login(email.trim(), password);

      navigate("/", { replace: true });

    } catch (err) {
      setError(err.message);

    } finally {
      setSubmitting(false);
    }
  }


  return (
    <div className="auth-page">

      <div className="auth-card">

        <div className="auth-brand">

          <div className="brand-icon">T</div>

          <h1>TraceForge</h1>

          <p>API Monitoring & Incident Intelligence</p>

        </div>


        <div className="auth-heading">

          <h2>Welcome back</h2>

          <p>Login to access your monitoring dashboard.</p>

        </div>


        {registrationMessage && (
          <div className="auth-success" role="status">
            {registrationMessage}
          </div>
        )}


        <form onSubmit={handleSubmit}>

          <div className="form-group">

            <label htmlFor="email">
              Email Address
            </label>

            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
            />

          </div>


          <div className="form-group">

            <label htmlFor="password">
              Password
            </label>

            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="current-password"
              required
            />

          </div>


          {error && (
            <div className="auth-error">
              {error}
            </div>
          )}


          <button
            type="submit"
            className="auth-button"
            disabled={submitting}
          >
            {submitting ? "Logging in..." : "Login"}
          </button>

        </form>


        <div className="auth-footer">

          Don't have an account?

          <Link to="/register">
            Create account
          </Link>

        </div>

      </div>

    </div>
  );
}


export default Login;