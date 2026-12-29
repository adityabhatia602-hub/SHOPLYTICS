import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import Alert from "../components/Alert";
import FormField from "../components/FormField";
import { useAuth } from "../context/AuthContext";
import { getApiErrorMessage } from "../services/api";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const from = location.state?.from?.pathname || "/";

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login({ email: form.email.trim(), password: form.password });
      navigate(from, { replace: true });
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not sign in. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <p className="text-xs font-bold tracking-[0.18em] text-brand uppercase">Welcome back</p>
      <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink sm:text-4xl">
        Sign in to your workspace
      </h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Enter your account details to see your business overview.
      </p>

      <form onSubmit={handleSubmit} className="mt-8 space-y-5" noValidate={false}>
        {error && <Alert variant="error">{error}</Alert>}

        <FormField
          id="email"
          label="Email address"
          type="email"
          value={form.email}
          onChange={update}
          placeholder="you@business.com"
          autoComplete="email"
          maxLength={255}
        />

        <FormField
          id="password"
          label="Password"
          type="password"
          value={form.password}
          onChange={update}
          placeholder="Enter your password"
          autoComplete="current-password"
          maxLength={72}
        />

        <button type="submit" disabled={submitting} className="btn-primary">
          {submitting ? "Signing in..." : "Sign in"}
        </button>
      </form>

      <p className="mt-6 text-sm text-muted">
        New to Shoplytics?{" "}
        <Link to="/register" className="font-semibold text-brand hover:text-brand-dark">
          Create an account
        </Link>
      </p>
    </div>
  );
}
