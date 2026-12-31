import { useState } from "react";

/** A recovery code is shown once, so ask the student to confirm they saved it. */
export default function RecoveryCode({ code, onDone }: { code: string; onDone: () => void }) {
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState(false);
  return (
    <div className="space-y-3">
      <h2 className="text-lg font-semibold">Save your recovery code</h2>
      <p className="text-sm text-muted">It is the only way to reset a forgotten password. It will not be shown again.</p>
      <code className="block select-all break-all rounded-lg bg-soft p-3 text-center text-base">{code}</code>
      <button type="button" className="btn w-full" onClick={() => navigator.clipboard.writeText(code).then(() => setCopied(true))}>
        {copied ? "Copied" : "Copy code"}
      </button>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={saved} onChange={(e) => setSaved(e.target.checked)} />I have saved it somewhere safe
      </label>
      <button type="button" className="btn btn-primary w-full" disabled={!saved} onClick={onDone}>Continue</button>
    </div>
  );
}
