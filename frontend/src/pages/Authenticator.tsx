import { ShieldCheck } from "lucide-react";
import QRCode from "qrcode";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Card, ErrorBox, PageHeader } from "../components/ui";
import { api } from "../services/api";
import type { User } from "../types";

type Setup = { secret: string; uri: string; image: string };

export default function Authenticator({ user, onUser }: { user: User; onUser: (u: User) => void }) {
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [setup, setSetup] = useState<Setup>();
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try { await work(); } catch (err) { setError((err as Error).message); }
    setBusy(false);
  };
  const reset = () => { setPassword(""); setOtp(""); setSetup(undefined); setCopied(false); };

  const start = (e: React.FormEvent) => {
    e.preventDefault();
    run(async () => {
      const data = await api.post<{ secret: string; uri: string }>("/auth/2fa/setup", { password });
      setSetup({ ...data, image: await QRCode.toDataURL(data.uri, { margin: 2, width: 220 }) });
    });
  };
  const verify = (e: React.FormEvent) => {
    e.preventDefault();
    run(async () => { onUser(await api.post<User>("/auth/2fa/enable", { code: otp.replace(/\s/g, "") })); reset(); });
  };
  const turnOff = (e: React.FormEvent) => {
    e.preventDefault();
    run(async () => { onUser(await api.post<User>("/auth/2fa/disable", { password })); reset(); });
  };

  const passwordField = (
    <label className="block">Your password<input className="input" type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
  );

  return (
    <>
      <PageHeader title="Authenticator app" subtitle="Ask for a 6-digit code from your phone each time you sign in." />
      <div className="max-w-xl space-y-4 text-sm">
        {user.two_factor ? (
          <Card title="Two-step sign-in is on">
            <div className="space-y-3">
              <p className="flex items-center gap-2"><ShieldCheck size={18} className="text-emerald-500" />Signing in as {user.email} now needs a code from your app.</p>
              <p className="text-muted">Lost your phone? Use “Forgot password?” with your recovery code. That turns this off so you can set it up again. If you have no recovery code, create one in <Link to="/settings" className="text-accent">Settings</Link>.</p>
              <form onSubmit={turnOff} className="space-y-3 border-t border-line pt-3">
                {passwordField}
                {error && <ErrorBox message={error} />}
                <button className="btn btn-danger" disabled={busy}>Turn off</button>
              </form>
            </div>
          </Card>
        ) : !setup ? (
          <Card title="Set it up">
            <form onSubmit={start} className="space-y-3">
              <p>Install any authenticator app first, for example Google Authenticator, Microsoft Authenticator, Authy or 1Password.</p>
              {passwordField}
              {error && <ErrorBox message={error} />}
              <div className="flex items-center gap-3">
                <button className="btn btn-primary" disabled={busy}>Show QR code</button>
                <Link to="/" className="text-muted">Skip for now</Link>
              </div>
            </form>
          </Card>
        ) : (
          <>
            <Card title="1. Add this account to your app">
              <div className="space-y-3">
                <p>Scan the QR code with your authenticator app.</p>
                <img src={setup.image} alt="QR code for your authenticator app" width={220} height={220} className="rounded-lg" />
                <p className="text-muted">Can't scan? <a href={setup.uri} className="text-accent">Open in an app on this device</a>, or enter this key by hand (time-based, 6 digits):</p>
                <code className="block select-all break-all rounded bg-soft p-2">{setup.secret}</code>
                <button type="button" className="btn" onClick={() => navigator.clipboard.writeText(setup.secret).then(() => setCopied(true))}>{copied ? "Copied" : "Copy key"}</button>
              </div>
            </Card>
            <Card title="2. Enter the code it shows">
              <form onSubmit={verify} className="space-y-3">
                <label className="block">6-digit code<input className="input" required inputMode="numeric" autoComplete="one-time-code" maxLength={7} value={otp} onChange={(e) => setOtp(e.target.value)} /></label>
                {error && <ErrorBox message={error} />}
                <div className="flex gap-2">
                  <button className="btn btn-primary" disabled={busy}>Verify and turn on</button>
                  <button type="button" className="btn" onClick={() => { reset(); setError(""); }}>Cancel</button>
                </div>
              </form>
            </Card>
          </>
        )}
      </div>
    </>
  );
}
