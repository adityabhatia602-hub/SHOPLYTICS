import { Link } from "react-router-dom";
import Logo from "../components/Logo";

export default function NotFoundPage() {
  return (
    <div className="grid min-h-screen place-items-center bg-paper px-6">
      <div className="max-w-md text-center">
        <div className="mb-8 flex justify-center">
          <Logo />
        </div>
        <p className="font-display text-6xl font-semibold text-brand">404</p>
        <h1 className="mt-3 font-display text-2xl font-semibold text-ink">Page not found</h1>
        <p className="mt-3 text-sm text-muted">
          The page you are looking for does not exist or has moved.
        </p>
        <Link to="/" className="btn-primary mt-8 inline-flex w-auto px-6">
          Back to dashboard
        </Link>
      </div>
    </div>
  );
}
