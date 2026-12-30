import { useState } from "react";
import { Link } from "react-router-dom";

import { requestPasswordReset } from "../services/api";
import "./Auth.css";

function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setSuccess("");

    const trimmedEmail = email.trim();

    if (!trimmedEmail) {
      setError("Please enter your email address.");
      return;
    }

    setSubmitting(true);

    try {
      await requestPasswordReset(trimmedEmail);

      setSuccess(
        "If an account exists with this email address, a password reset link has been sent. Please check your inbox."
      );
    } catch (err) {
      setError(
        err?.message ||
        "Unable to process your request. Please try again."
      );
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
          <h2>Forgot Password?</h2>
          <p>
            Enter your registered email address. We will send
            you a link to reset your password.
          </p>
        </div>

        {success && (
          <div className="auth-success" role="status">
            {success}
          </div>
        )}

        {error && (
          <div className="auth-error" role="alert">
            {error}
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
              placeholder="Enter your registered email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="email"
              required
              disabled={submitting}
            />
          </div>

          <button
            type="submit"
            className="auth-button"
            disabled={submitting}
          >
            {submitting
              ? "Sending reset link..."
              : "Send Reset Link"}
          </button>

        </form>

        <div className="auth-footer">
          Remember your password?
          <Link to="/login">Back to Login</Link>
        </div>

      </div>
    </div>
  );
}

export default ForgotPassword;