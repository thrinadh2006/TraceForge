import { useState } from "react";

import {
  Link,
  Navigate,
  useNavigate,
} from "react-router-dom";

import { useAuth } from "../context/AuthContext";


function Register() {
  const navigate = useNavigate();

  const { register, isAuthenticated, loading } = useAuth();


  const [name, setName] = useState("");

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
      await register({
        name: name.trim(),
        email: email.trim(),
        password,
      });

      navigate("/login", {
        replace: true,
        state: {
          message: "Registration successful. Please login.",
        },
      });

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

          <h2>Create your account</h2>

          <p>Start monitoring your APIs with TraceForge.</p>

        </div>


        <form onSubmit={handleSubmit}>

          <div className="form-group">

            <label htmlFor="name">
              Full Name
            </label>

            <input
              id="name"
              type="text"
              placeholder="Enter your name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              autoComplete="name"
              required
            />

          </div>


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
              placeholder="Create a password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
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
            {submitting ? "Creating account..." : "Create Account"}
          </button>

        </form>


        <div className="auth-footer">

          Already have an account?

          <Link to="/login">
            Login
          </Link>

        </div>

      </div>

    </div>
  );
}


export default Register;