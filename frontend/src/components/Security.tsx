import QRCode from "qrcode";
import { useState } from "react";
import { api } from "../services/api";
import type { User } from "../types";
import RecoveryCode from "./RecoveryCode";
import { Card, ErrorBox } from "./ui";

type Action = "code" | "enable" | "disable" | "delete";
const TITLES: Record<Action, string> = {
  code: "Create a new recovery code", enable: "Turn on two-step sign-in",
  disable: "Turn off two-step sign-in", delete: "Delete my account",
};

export default function Security({ user, onUser }: { user: User; onUser: (u: User) => void }) {
  const [action, setAction] = useState<Action>();
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [setup, setSetup] = useState<{ secret: string; image: string }>();
  const [code, setCode] = useState("");
  const [error, setError] = useState("");

  const close = () => { setAction(undefined); setPassword(""); setOtp(""); setSetup(undefined); setCode(""); setError(""); };
  const refresh = () => api.get<User>("/auth/me").then(onUser);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      if (action === "code") {
        setCode((await api.post<{ recovery_code: string }>("/auth/recovery-code", { password })).recovery_code);
      } else if (action === "enable" && !setup) {
        const data = await api.post<{ secret: string; uri: string }>("/auth/2fa/setup", { password });
        setSetup({ secret: data.secret, image: await QRCode.toDataURL(data.uri, { margin: 1, width: 200 }) });
      } else if (action === "enable") {
        onUser(await api.post<User>("/auth/2fa/enable", { code: otp }));
        close();
      } else if (action === "disable") {
        onUser(await api.post<User>("/auth/2fa/disable", { password }));
        close();
      } else {
        await api.post("/auth/delete-account", { password });
        window.dispatchEvent(new Event("signed-out"));
      }
    } catch (err) {
      setError((err as Error).message);
    }
  }

  const open = (next: Action) => { close(); setAction(next); };

  return (
    <Card title="Security">
      <div className="space-y-3 text-sm">
        {!user.has_recovery_code && <p className="text-rose-600 dark:text-rose-400">You have no recovery code yet. Create one so you can reset a forgotten password.</p>}
        <p>Two-step sign-in is <b>{user.two_factor ? "on" : "off"}</b>.</p>
        <div className="flex flex-wrap gap-2">
          <button className="btn" onClick={() => open(user.two_factor ? "disable" : "enable")}>{user.two_factor ? "Turn off two-step sign-in" : "Set up authenticator app"}</button>
          <button className="btn" onClick={() => open("code")}>New recovery code</button>
          <button className="btn btn-danger" onClick={() => open("delete")}>Delete account</button>
        </div>
        {action && (code ? <div className="max-w-sm"><RecoveryCode code={code} onDone={() => { close(); refresh(); }} /></div> : (
          <form onSubmit={submit} className="max-w-sm space-y-3 rounded-xl border border-line p-4">
            <h3 className="font-medium">{TITLES[action]}</h3>
            {action === "delete" && <p className="text-muted">This permanently deletes your progress, notes and history. It cannot be undone.</p>}
            {setup ? <>
              <p className="text-muted">Scan this in Google Authenticator, Microsoft Authenticator or a similar app, or type the key in.</p>
              <img src={setup.image} alt="QR code for your authenticator app" width={200} height={200} className="rounded-lg" />
              <code className="block select-all break-all rounded bg-soft p-2">{setup.secret}</code>
              <label className="block">6-digit code<input className="input" required inputMode="numeric" autoComplete="one-time-code" value={otp} onChange={(e) => setOtp(e.target.value)} /></label>
            </> : <label className="block">Your password<input className="input" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>}
            {error && <ErrorBox message={error} />}
            <div className="flex gap-2">
              <button className={`btn ${action === "delete" ? "btn-danger" : "btn-primary"}`}>{action === "delete" ? "Delete permanently" : "Continue"}</button>
              <button type="button" className="btn" onClick={close}>Cancel</button>
            </div>
          </form>
        ))}
      </div>
    </Card>
  );
}
