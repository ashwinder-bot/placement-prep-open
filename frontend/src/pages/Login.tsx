import { Users } from "lucide-react";
import { useState } from "react";
import { ErrorBox } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { User } from "../types";

export default function Login({ onLogin }: { onLogin: (user: User) => void }) {
  const [register, setRegister] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "", invite_code: "", signup_code: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const config = useApi<{ signup_code_required: boolean }>("/config");
  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [key]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onLogin(await api.post<User>(register ? "/auth/register" : "/auth/login",
        register ? form : { email: form.email, password: form.password }));
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <form onSubmit={submit} className="fade-in w-full max-w-sm space-y-3 rounded-2xl border border-line bg-panel p-6">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-semibold"><Users className="text-accent" />Placement Prep</h1>
          <p className="mt-1 text-sm text-muted">{register ? "Create your own account. Progress is tracked separately for each student." : "Sign in to continue your preparation."}</p>
        </div>
        {register && <label className="block text-sm">Name<input className="input" required value={form.name} onChange={set("name")} autoComplete="name" /></label>}
        <label className="block text-sm">Email<input className="input" type="email" required value={form.email} onChange={set("email")} autoComplete="email" /></label>
        <label className="block text-sm">Password<input className="input" type="password" required minLength={register ? 8 : 1} value={form.password} onChange={set("password")} autoComplete={register ? "new-password" : "current-password"} /></label>
        {register && <>
          {config.data?.signup_code_required && <label className="block text-sm">Signup code<input className="input" required value={form.signup_code} onChange={set("signup_code")} /></label>}
          <label className="block text-sm">Team invite code <span className="text-muted">(leave empty if you are first)</span><input className="input" value={form.invite_code} onChange={set("invite_code")} /></label>
        </>}
        {error && <ErrorBox message={error} />}
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? "Please wait..." : register ? "Create account" : "Sign in"}</button>
        <button type="button" className="w-full cursor-pointer text-sm text-accent" onClick={() => { setRegister(!register); setError(""); }}>
          {register ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </div>
  );
}
