import { CalendarDays, Repeat, Trophy, Users } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import RecoveryCode from "../components/RecoveryCode";
import { ErrorBox } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api, ApiError } from "../services/api";
import type { User } from "../types";

type Mode = "signin" | "register" | "reset";
const HEADINGS: Record<Mode, [string, string]> = {
  signin: ["Welcome back", "Sign in to continue your preparation."],
  register: ["Create your account", "Your progress is tracked separately."],
  reset: ["Reset your password", "Use the recovery code you saved when you signed up."],
};
const POINTS = [
  [CalendarDays, "A day-by-day plan for DSA, core CS and SQL"],
  [Repeat, "Spaced revision so solved problems stay solved"],
  [Trophy, "A leaderboard to compete with your group"],
] as const;

export default function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const [mode, setMode] = useState<Mode>("signin");
  const [form, setForm] = useState({ name: "", email: "", password: "", invite_code: "", signup_code: "", recovery_code: "", otp: "" });
  const [needOtp, setNeedOtp] = useState(false);
  const [show, setShow] = useState(false);
  const [issued, setIssued] = useState<User & { recovery_code: string }>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const config = useApi<{ signup_code_required: boolean }>("/config");
  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [key]: e.target.value });
  const go = (next: Mode) => { setMode(next); setError(""); setNeedOtp(false); setForm({ ...form, password: "", otp: "" }); };

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const { name, email, password, invite_code, signup_code, recovery_code, otp } = form;
    try {
      if (mode === "signin") onLogin(await api.post<User>("/auth/login", { email, password, otp: otp.replace(/\s/g, "") }));
      else setIssued(await api.post<User & { recovery_code: string }>(
        mode === "register" ? "/auth/register" : "/auth/reset",
        mode === "register" ? { name, email, password, invite_code, signup_code } : { email, recovery_code, new_password: password }));
    } catch (err) {
      const message = (err as ApiError).message;
      if (message.includes("authenticator app")) setNeedOtp(true);
      else setError(message);
    }
    setBusy(false);
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <aside className="hidden flex-col justify-center gap-6 bg-accent p-12 text-white lg:flex">
        <div className="flex items-center gap-2 text-2xl font-semibold"><Users />Placement Prep</div>
        <p className="max-w-md text-3xl font-semibold leading-tight">Prepare for placements together.</p>
        <ul className="space-y-3">
          {POINTS.map(([Icon, text]) => <li key={text} className="flex items-center gap-3"><Icon size={18} />{text}</li>)}
        </ul>
      </aside>
      <main className="flex items-center justify-center p-4">
        <div className="fade-in w-full max-w-sm rounded-2xl border border-line bg-panel p-6">
          <div className="mb-4 flex items-center gap-2 font-semibold lg:hidden"><Users size={18} className="text-accent" />Placement Prep</div>
          {issued ? <RecoveryCode code={issued.recovery_code} onDone={() => { if (mode === "register") navigate("/authenticator"); onLogin(issued); }} /> : (
            needOtp ? (
            <form onSubmit={submit} className="space-y-3">
              <div>
                <h1 className="text-xl font-semibold">Enter your code</h1>
                <p className="mt-1 text-sm text-muted">Open your authenticator app and type the 6-digit code for {form.email}.</p>
              </div>
              <label className="block text-sm">Authenticator code<input className="input text-center text-xl tracking-widest" required autoFocus inputMode="numeric" autoComplete="one-time-code" maxLength={7} value={form.otp} onChange={set("otp")} /></label>
              {error && <ErrorBox message={error} />}
              <button className="btn btn-primary w-full !py-2" disabled={busy}>{busy ? "Please wait..." : "Verify and sign in"}</button>
              <div className="flex justify-between text-sm text-accent">
                <button type="button" className="cursor-pointer" onClick={() => go("signin")}>Back</button>
                <button type="button" className="cursor-pointer" onClick={() => go("reset")}>Lost your phone?</button>
              </div>
            </form>
          ) : (
            <form onSubmit={submit} className="space-y-3">
              <div>
                <h1 className="text-xl font-semibold">{HEADINGS[mode][0]}</h1>
                <p className="mt-1 text-sm text-muted">{HEADINGS[mode][1]}</p>
              </div>
              {mode === "register" && <label className="block text-sm">Name<input className="input" required value={form.name} onChange={set("name")} autoComplete="name" /></label>}
              <label className="block text-sm">Email<input className="input" type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></label>
              {mode === "reset" && <label className="block text-sm">Recovery code<input className="input" required value={form.recovery_code} onChange={set("recovery_code")} autoComplete="off" /></label>}
              <div className="text-sm">
                <div className="flex justify-between">
                  <label htmlFor="password">{mode === "reset" ? "New password" : "Password"}</label>
                  <button type="button" className="cursor-pointer text-xs text-accent" onClick={() => setShow(!show)}>{show ? "Hide" : "Show"}</button>
                </div>
                <input id="password" className="input" type={show ? "text" : "password"} required minLength={mode === "signin" ? 1 : 8} value={form.password} onChange={set("password")} autoComplete={mode === "signin" ? "current-password" : "new-password"} />
                {mode !== "signin" && <span className="text-xs text-muted">At least 8 characters.</span>}
              </div>
              {mode === "register" && <>
                {config.data?.signup_code_required && <label className="block text-sm">Signup code<input className="input" required value={form.signup_code} onChange={set("signup_code")} /></label>}
                <label className="block text-sm">Group invite code <span className="text-muted">(empty to start a new group)</span><input className="input" value={form.invite_code} onChange={set("invite_code")} /></label>
                <p className="text-xs text-muted">People in your group can see your name, progress and mock interview feedback.</p>
              </>}
              {error && <ErrorBox message={error} />}
              <button className="btn btn-primary w-full !py-2" disabled={busy}>
                {busy ? "Please wait..." : mode === "register" ? "Create account" : mode === "reset" ? "Reset password" : "Sign in"}
              </button>
              <div className="flex justify-between text-sm text-accent">
                <button type="button" className="cursor-pointer" onClick={() => go(mode === "signin" ? "register" : "signin")}>{mode === "signin" ? "Create an account" : "Back to sign in"}</button>
                {mode === "signin" && <button type="button" className="cursor-pointer" onClick={() => go("reset")}>Forgot password?</button>}
              </div>
            </form>
          ))}
        </div>
      </main>
    </div>
  );
}
