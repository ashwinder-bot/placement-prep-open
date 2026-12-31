import { AlertCircle, Inbox, Loader2, Star, X } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { titleCase } from "../utils/format";

export function Card({ title, action, children, className = "" }: {
  title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string;
}) {
  return (
    <section className={`min-w-0 rounded-xl border border-line bg-panel p-4 ${className}`}>
      {(title || action) && (
        <header className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold">{title}</h2>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function PageHeader({ title, subtitle, children }: { title: string; subtitle?: ReactNode; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  );
}

const TONES: Record<string, string> = {
  gray: "bg-soft text-muted",
  blue: "bg-blue-500/12 text-blue-700 dark:text-blue-300",
  green: "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300",
  amber: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  red: "bg-rose-500/12 text-rose-700 dark:text-rose-300",
  violet: "bg-violet-500/12 text-violet-700 dark:text-violet-300",
};
const BADGE_TONE: Record<string, string> = {
  not_started: "gray", in_progress: "blue", completed: "green", needs_practice: "red", due: "amber",
  scheduled: "gray", mastered: "violet", Easy: "green", Medium: "amber", Hard: "red", "Must Do": "violet",
  Important: "blue", Optional: "gray",
};

export function Badge({ value, label, tone }: { value?: string; label?: ReactNode; tone?: string }) {
  const color = TONES[tone ?? BADGE_TONE[value ?? ""] ?? "gray"];
  const text = label ?? (value === "due" ? "Revision due" : titleCase(value ?? ""));
  return <span className={`inline-block whitespace-nowrap rounded-md px-1.5 py-0.5 text-xs font-medium ${color}`}>{text}</span>;
}

export function Bar({ value, color = "var(--accent)" }: { value: number; color?: string }) {
  return (
    <div className="h-2 overflow-hidden rounded-full bg-soft" role="progressbar" aria-valuenow={Math.round(value)} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full transition-all" style={{ width: `${Math.min(value, 100)}%`, background: color }} />
    </div>
  );
}

export function Ring({ value, label, size = 96 }: { value: number; label: string; size?: number }) {
  const r = 42, c = 2 * Math.PI * r;
  return (
    <figure className="flex flex-col items-center gap-1">
      <svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label={`${label}: ${Math.round(value)}%`}>
        <circle cx="50" cy="50" r={r} fill="none" stroke="var(--soft)" strokeWidth="9" />
        <circle cx="50" cy="50" r={r} fill="none" stroke="var(--accent)" strokeWidth="9" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - Math.min(value, 100) / 100)} transform="rotate(-90 50 50)" />
        <text x="50" y="57" textAnchor="middle" fontSize="21" fontWeight="600" fill="var(--ink)">{Math.round(value)}%</text>
      </svg>
      <figcaption className="text-xs text-muted">{label}</figcaption>
    </figure>
  );
}

export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-panel p-3">
      <div className="text-xs text-muted">{label}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{value}</div>
      {hint && <div className="text-xs text-muted">{hint}</div>}
    </div>
  );
}

export function Loading() {
  return <div className="flex justify-center p-10 text-muted" role="status"><Loader2 className="animate-spin" aria-label="Loading" /></div>;
}
export function ErrorBox({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div role="alert" className="flex items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/8 p-3 text-sm">
      <AlertCircle size={16} className="shrink-0 text-rose-500" />
      <span className="flex-1">{message}</span>
      {retry && <button className="btn" onClick={retry}>Retry</button>}
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return <div className="flex flex-col items-center gap-2 p-8 text-center text-sm text-muted"><Inbox size={22} />{children}</div>;
}

export function Overlay({ title, onClose, children, side }: {
  title: ReactNode; onClose: () => void; children: ReactNode; side?: boolean;
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className={`fixed inset-0 z-40 flex bg-black/45 ${side ? "justify-end" : "items-center justify-center p-4"}`}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" className={`fade-in flex flex-col bg-panel shadow-xl ${side ? "h-full w-full max-w-xl border-l border-line" : "max-h-[92vh] w-full max-w-lg rounded-xl border border-line"}`}>
        <header className="flex items-start justify-between gap-3 border-b border-line p-4">
          <h2 className="font-semibold">{title}</h2>
          <button className="btn !p-1.5" onClick={onClose} aria-label="Close"><X size={16} /></button>
        </header>
        <div className="overflow-y-auto p-4">{children}</div>
      </div>
    </div>
  );
}

export function Stars({ value, onChange, label }: { value: number; onChange: (v: number) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="flex">
      {[1, 2, 3, 4, 5].map((n) => (
        <button key={n} type="button" role="radio" aria-checked={value === n} aria-label={`${label} ${n}`}
          className="cursor-pointer p-0.5" onClick={() => onChange(n === value ? 0 : n)}>
          <Star size={18} className={n <= value ? "fill-amber-400 text-amber-400" : "text-muted"} />
        </button>
      ))}
    </div>
  );
}

export function Select({ value, onChange, options, all, label }: {
  value: string; onChange: (v: string) => void; options: (string | [string | number, string])[]; all?: string; label: string;
}) {
  return (
    <select aria-label={label} className="input !w-auto" value={value} onChange={(e) => onChange(e.target.value)}>
      {all !== undefined && <option value="">{all}</option>}
      {options.map((o) => {
        const [v, text] = Array.isArray(o) ? o : [o, titleCase(o)];
        return <option key={v} value={v}>{text}</option>;
      })}
    </select>
  );
}

export interface Field {
  name: string; label: string; required?: boolean; min?: number; max?: number; step?: string;
  type?: "text" | "textarea" | "number" | "date" | "time" | "select" | "checkbox" | "url" | "password";
  options?: (string | [string | number, string])[];
}

/** One form dialog for every create/edit screen. */
export function FormModal({ title, fields, initial = {}, onSubmit, onClose, submitLabel = "Save" }: {
  title: string; fields: Field[]; initial?: object; submitLabel?: string; onClose: () => void;
  onSubmit: (values: Record<string, any>) => Promise<unknown>;
}) {
  const [values, setValues] = useState<Record<string, any>>(() =>
    Object.fromEntries(fields.map((f) => {
      const given = (initial as Record<string, any>)[f.name];
      const first = f.options?.[0];
      const fallback = f.type === "checkbox" ? false : f.type === "select" && first !== undefined ? (Array.isArray(first) ? first[0] : first) : "";
      return [f.name, given ?? fallback];
    })));
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const out: Record<string, any> = {};
    for (const f of fields) {
      const v = values[f.name];
      if (f.type === "number") out[f.name] = v === "" ? 0 : Number(v);
      else if (f.type === "date") out[f.name] = v === "" ? null : v;
      else out[f.name] = v;
    }
    try {
      await onSubmit(out);
      onClose();
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <Overlay title={title} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        {fields.map((f) => (
          <label key={f.name} className={`block text-sm ${f.type === "checkbox" ? "flex items-center gap-2" : ""}`}>
            {f.type === "checkbox" && <input type="checkbox" checked={values[f.name]} onChange={(e) => setValues({ ...values, [f.name]: e.target.checked })} />}
            <span className="mb-1 block font-medium">{f.label}</span>
            {f.type === "textarea" ? (
              <textarea className="input min-h-20" required={f.required} value={values[f.name]} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} />
            ) : f.type === "select" ? (
              <select className="input" value={values[f.name]} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}>
                {f.options!.map((o) => {
                  const [v, text] = Array.isArray(o) ? o : [o, titleCase(o)];
                  return <option key={v} value={v}>{text}</option>;
                })}
              </select>
            ) : f.type !== "checkbox" ? (
              <input className="input" type={f.type ?? "text"} required={f.required} min={f.min} max={f.max} step={f.step}
                value={values[f.name]} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })} />
            ) : null}
          </label>
        ))}
        {error && <ErrorBox message={error} />}
        <div className="flex justify-end gap-2 pt-1">
          <button type="button" className="btn" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Saving..." : submitLabel}</button>
        </div>
      </form>
    </Overlay>
  );
}

let notify: (message: string) => void = () => {};
/** Run a write from a button and surface failures. */
export async function attempt(action: Promise<unknown>) {
  try {
    await action;
    return true;
  } catch (e) {
    notify((e as Error).message);
    return false;
  }
}
export function Toaster() {
  const [message, setMessage] = useState("");
  useEffect(() => {
    let timer: number;
    notify = (m) => {
      setMessage(m);
      clearTimeout(timer);
      timer = window.setTimeout(() => setMessage(""), 5000);
    };
    return () => { clearTimeout(timer); notify = () => {}; };
  }, []);
  if (!message) return null;
  return <div role="alert" className="fade-in fixed bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-lg bg-rose-600 px-4 py-2 text-sm text-white shadow-lg">{message}</div>;
}
