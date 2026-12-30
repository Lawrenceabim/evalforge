import { ArrowLeft } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router";

type Variant = "primary" | "outline" | "ghost";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-accent text-accent-ink hover:brightness-110 font-semibold",
  outline: "border border-line-strong text-fg hover:border-mute hover:bg-raised",
  ghost: "text-dim hover:text-fg hover:bg-raised",
};

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: "sm" | "md";
};

function buttonClass(variant: Variant, size: "sm" | "md"): string {
  const sizing = size === "sm" ? "h-8 px-3 text-xs" : "h-9 px-4 text-sm";
  return `inline-flex items-center justify-center gap-2 rounded-md transition disabled:pointer-events-none disabled:opacity-40 ${sizing} ${VARIANTS[variant]}`;
}

export function Button({
  variant = "outline",
  size = "md",
  className = "",
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <button type={type} className={`${buttonClass(variant, size)} ${className}`} {...props} />
  );
}

/** Looks like a button, but is a link the browser downloads. */
export function DownloadLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} download className={buttonClass("outline", "sm")}>
      {children}
    </a>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  back,
}: {
  eyebrow?: ReactNode;
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  back?: { to: string; label: string };
}) {
  return (
    <header className="animate-rise space-y-3">
      {back && (
        <Link
          to={back.to}
          className="inline-flex items-center gap-1.5 text-xs text-dim transition hover:text-accent"
        >
          <ArrowLeft className="size-3.5" /> {back.label}
        </Link>
      )}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0 space-y-1.5">
          {eyebrow && <div className="label-caps">{eyebrow}</div>}
          <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
          {description && <div className="max-w-2xl text-sm text-dim">{description}</div>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </header>
  );
}

export function Alert({ children }: { children: ReactNode }) {
  return (
    <p
      role="alert"
      className="rounded-md border border-fail/30 bg-fail/10 px-3 py-2 text-sm text-fail"
    >
      {children}
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-line-strong px-6 py-12 text-center text-sm text-dim">
      {children}
    </div>
  );
}

export function Loading({ label = "loading" }: { label?: string }) {
  return (
    <p className="num text-xs text-mute">
      {label}
      <span className="animate-blink">_</span>
    </p>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return (
    <kbd className="num rounded border border-line-strong bg-base px-1.5 py-0.5 text-[10px] text-dim">
      {children}
    </kbd>
  );
}

export function Stat({
  label,
  value,
  sub,
  tone = "fg",
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  tone?: "fg" | "pass" | "fail" | "accent";
}) {
  const color = { fg: "text-fg", pass: "text-pass", fail: "text-fail", accent: "text-accent" }[
    tone
  ];
  return (
    <div className="panel px-4 py-3">
      <div className="label-caps">{label}</div>
      <div className={`num mt-1 text-2xl font-medium ${color}`}>{value}</div>
      {sub && <div className="num mt-0.5 text-xs text-mute">{sub}</div>}
    </div>
  );
}

/** One bar split into passed / failed / errored / still to do. */
export function ScoreBar({
  passed,
  failed,
  errored,
  total,
  className = "h-1.5",
}: {
  passed: number;
  failed: number;
  errored: number;
  total: number;
  className?: string;
}) {
  const pct = (n: number) => (total > 0 ? `${(n / total) * 100}%` : "0%");
  return (
    <div className={`flex overflow-hidden rounded-full bg-pending ${className}`}>
      <div className="bg-pass transition-all duration-500" style={{ width: pct(passed) }} />
      <div className="bg-fail transition-all duration-500" style={{ width: pct(failed) }} />
      <div
        className="bg-fail/40 transition-all duration-500"
        style={{
          width: pct(errored),
          backgroundImage:
            "repeating-linear-gradient(45deg, transparent 0 3px, rgba(0,0,0,.35) 3px 6px)",
        }}
      />
    </div>
  );
}

export function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  label: string;
}) {
  return (
    <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-dim select-none">
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="peer sr-only"
      />
      <span className="relative h-4 w-7 rounded-full bg-line-strong transition peer-checked:bg-accent peer-focus-visible:outline-2 peer-focus-visible:outline-accent after:absolute after:top-0.5 after:left-0.5 after:size-3 after:rounded-full after:bg-fg after:transition peer-checked:after:translate-x-3 peer-checked:after:bg-accent-ink" />
      {label}
    </label>
  );
}
