export default function Alert({ variant = "error", children }) {
  const styles = {
    error: "border-danger/20 bg-danger-soft text-danger",
    success: "border-brand/20 bg-brand-soft text-brand-dark",
    info: "border-line bg-white text-ink-soft",
  };
  return (
    <div
      role={variant === "error" ? "alert" : "status"}
      className={`rounded-xl border px-3.5 py-2.5 text-sm font-medium ${styles[variant]}`}
    >
      {children}
    </div>
  );
}
