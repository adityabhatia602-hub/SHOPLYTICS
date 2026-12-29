import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Alert from "../components/Alert";
import FormField from "../components/FormField";
import { useAuth } from "../context/AuthContext";
import { getApiErrorMessage } from "../services/api";

const BUSINESS_TYPES = [
  "Retail store",
  "Grocery / supermarket",
  "Clothing / fashion",
  "Electronics",
  "Food and beverage",
  "Other",
];

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    business_name: "",
    business_type: BUSINESS_TYPES[0],
    location: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    setSubmitting(true);
    try {
      await register({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
        business_name: form.business_name.trim(),
        business_type: form.business_type || null,
        location: form.location.trim() || null,
      });
      navigate("/", { replace: true });
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not create the account. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <p className="text-xs font-bold tracking-[0.18em] text-brand uppercase">Get started</p>
      <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink sm:text-4xl">
        Set up your business workspace
      </h2>
      <p className="mt-3 text-sm leading-relaxed text-muted">
        Create your account and add your first business. You can start adding data in the next
        modules.
      </p>

      <form onSubmit={handleSubmit} className="mt-8 space-y-5">
        {error && <Alert variant="error">{error}</Alert>}

        <FormField
          id="name"
          label="Your full name"
          value={form.name}
          onChange={update}
          placeholder="e.g. Asha Rao"
          autoComplete="name"
          minLength={2}
          maxLength={120}
        />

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
          placeholder="At least 8 characters"
          autoComplete="new-password"
          minLength={8}
          maxLength={72}
          hint="Use at least 8 characters. Do not reuse a password from another site."
        />

        <div className="rounded-2xl border border-line bg-white/60 p-4">
          <p className="mb-4 text-[10px] font-bold tracking-[0.18em] text-muted uppercase">
            Business details
          </p>
          <div className="space-y-4">
            <FormField
              id="business_name"
              label="Business name"
              value={form.business_name}
              onChange={update}
              placeholder="e.g. Asha General Store"
              autoComplete="organization"
              minLength={2}
              maxLength={160}
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField id="business_type" label="Business type">
                <select
                  id="business_type"
                  name="business_type"
                  value={form.business_type}
                  onChange={update}
                  className="field-input"
                >
                  {BUSINESS_TYPES.map((type) => (
                    <option key={type} value={type}>
                      {type}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField
                id="location"
                label="Location"
                value={form.location}
                onChange={update}
                placeholder="City or area"
                required={false}
                maxLength={255}
              />
            </div>
          </div>
        </div>

        <button type="submit" disabled={submitting} className="btn-primary">
          {submitting ? "Creating workspace..." : "Create account"}
        </button>
      </form>

      <p className="mt-6 text-sm text-muted">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-brand hover:text-brand-dark">
          Sign in
        </Link>
      </p>
    </div>
  );
}
