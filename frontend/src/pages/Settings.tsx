import { Copy, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { attempt, Card, Empty, ErrorBox, FormModal, Loading, PageHeader, Select } from "../components/ui";
import Security from "../components/Security";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Plan, Team, User } from "../types";
import { addDays, duration, isoDate, niceDate } from "../utils/format";

interface Sessions { items: { id: number; mine: boolean; label: string; minutes: number; started_at: string; shared: boolean }[] }

export default function Settings({ user, onUser }: { user: User; onUser: (u: User) => void }) {
  const plan = useApi<Plan>("/plan");
  const team = useApi<Team>("/team");
  const sessions = useApi<Sessions>("/sessions");
  const [p, setP] = useState({ start_date: "", duration_days: "90", target_date: "" });
  const [t, setT] = useState<Team>();
  const [intervals, setIntervals] = useState("");
  const [message, setMessage] = useState("");
  const [modal, setModal] = useState<"password" | "session" | null>(null);

  useEffect(() => { if (plan.data) setP({ start_date: plan.data.start_date, duration_days: String(plan.data.duration_days), target_date: plan.data.target_date }); },
    [plan.data?.start_date, plan.data?.duration_days, plan.data?.target_date]);
  useEffect(() => { if (team.data) { setT(team.data); setIntervals(team.data.revision_intervals.join(", ")); } }, [JSON.stringify(team.data)]);
  if (!plan.data || !t) return plan.error || team.error ? <ErrorBox message={plan.error || team.error} retry={plan.reload} /> : <Loading />;

  const say = async (action: Promise<unknown>, text: string) => { setMessage(""); if (await attempt(action)) setMessage(text); };
  const profile = (body: object) => attempt(api.patch<User>("/auth/me", body).then(onUser));

  return (
    <div className="space-y-4">
      <PageHeader title="Settings & Team" />
      {message && <div role="status" className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-sm">{message}</div>}
      <Card title="My study plan">
        <div className="grid gap-3 text-sm sm:grid-cols-3">
          <label>Start date<input type="date" className="input" value={p.start_date}
            onChange={(e) => setP({ ...p, start_date: e.target.value, target_date: e.target.value && addDays(e.target.value, Number(p.duration_days) - 1) })} /></label>
          <label>Length<div><Select label="Plan length" value={p.duration_days} options={[["60", "60 days (intensive)"], ["75", "75 days"], ["90", "90 days"]]}
            onChange={(v) => setP({ ...p, duration_days: v, target_date: addDays(p.start_date, Number(v) - 1) })} /></div></label>
          <label>Target completion date<input type="date" className="input" value={p.target_date} onChange={(e) => setP({ ...p, target_date: e.target.value })} /></label>
        </div>
        <p className="mt-2 text-xs text-muted">Unfinished tasks are redistributed. Completed work, notes and your own tasks are kept.</p>
        <button className="btn btn-primary mt-2" disabled={!p.start_date || !p.target_date} onClick={() => say(
          api.put<{ tasks_created: number; unscheduled_must_do: number }>("/plan", { ...p, duration_days: Number(p.duration_days) }).then((r) => {
            if (r.unscheduled_must_do) alert(`${r.unscheduled_must_do} Must Do problems do not fit before the target date. Move the date later or study them from the DSA bank.`);
          }), "Plan updated.")}>Save and redistribute</button>
      </Card>

      <Card title="Team">
        <div className="flex flex-wrap items-center gap-2 text-sm">
          Members: {t.members.map((m) => m.name).join(", ")} · Invite code <code className="rounded bg-soft px-2 py-1">{t.invite_code}</code>
          <button className="btn" onClick={() => say(navigator.clipboard.writeText(t.invite_code), "Invite code copied.")}><Copy size={14} />Copy</button>
        </div>
        <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
          <label>Team name<input className="input" value={t.name} onChange={(e) => setT({ ...t, name: e.target.value })} /></label>
          <label>Weekly problem target<input className="input" type="number" min={1} max={200} value={t.weekly_question_target} onChange={(e) => setT({ ...t, weekly_question_target: Number(e.target.value) })} /></label>
          <label>Weekly hour target<input className="input" type="number" min={1} max={100} value={t.weekly_hours_target} onChange={(e) => setT({ ...t, weekly_hours_target: Number(e.target.value) })} /></label>
        </div>
        <h3 className="mt-4 text-sm font-medium">Readiness weights</h3>
        <div className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
          {Object.entries(t.weight_labels).map(([key, label]) => (
            <label key={key}>{label}<input className="input" type="number" min={0} max={100} value={t.weights[key]} onChange={(e) => setT({ ...t, weights: { ...t.weights, [key]: Number(e.target.value) } })} /></label>
          ))}
        </div>
        <label className="mt-3 block text-sm">Revision intervals in days (applies to newly completed items)<input className="input" value={intervals} onChange={(e) => setIntervals(e.target.value)} /></label>
        <button className="btn btn-primary mt-3" onClick={() => say(api.patch("/team", {
          name: t.name, weekly_question_target: t.weekly_question_target, weekly_hours_target: t.weekly_hours_target, weights: t.weights,
          revision_intervals: intervals.split(",").map((s) => Number(s.trim())).filter(Boolean),
        }), "Team settings saved.")}>Save team settings</button>
      </Card>

      <Card title="My account">
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span>{user.name} · {user.email}</span>
          <label className="flex items-center gap-2">Preferred DSA language
            <Select label="Preferred language" value={user.preferred_language} onChange={(v) => profile({ preferred_language: v })} options={[["C++", "C++"], ["Python", "Python"], ["Java", "Java"], ["JavaScript", "JavaScript"]]} />
          </label>
          <button className="btn" onClick={() => setModal("password")}>Change password</button>
          <a className="btn" href="/api/export/progress.csv">Export progress CSV</a>
          <a className="btn" href="/api/export/roadmap.csv">Export roadmap CSV</a>
        </div>
      </Card>

      <Security user={user} onUser={onUser} />

      <Card title="Study log" action={<button className="btn" onClick={() => setModal("session")}>Add session</button>}>
        {!sessions.data?.items.some((s) => s.mine) ? <Empty>No study sessions yet. Use the timer in the top bar or add one here.</Empty> :
          sessions.data.items.filter((s) => s.mine).slice(0, 30).map((s) => (
            <div key={s.id} className="flex items-center justify-between gap-2 border-b border-line py-1.5 text-sm last:border-0">
              <span>{niceDate(s.started_at)} · {s.label || "Study session"}{s.shared && " · shared"}</span>
              <span className="flex items-center gap-2">{duration(s.minutes)}
                <button className="btn btn-danger !p-1" aria-label="Delete session" onClick={() => confirm("Delete this session?") && attempt(api.del(`/sessions/${s.id}`))}><Trash2 size={13} /></button></span>
            </div>
          ))}
      </Card>

      {modal === "password" && <FormModal title="Change password" onClose={() => setModal(null)}
        fields={[{ name: "current_password", label: "Current password", type: "password", required: true }, { name: "new_password", label: "New password (min 8)", type: "password", required: true }]}
        onSubmit={(v) => api.patch<User>("/auth/me", v).then((u) => { onUser(u); setMessage("Password changed."); })} />}
      {modal === "session" && <FormModal title="Add study session" onClose={() => setModal(null)} initial={{ date: isoDate(), minutes: 60 }}
        fields={[{ name: "label", label: "What did you study?" }, { name: "minutes", label: "Minutes", type: "number", min: 1, max: 720, required: true }, { name: "date", label: "Date", type: "date" }, { name: "shared", label: "Studied together / visible to group", type: "checkbox" }]}
        onSubmit={(v) => api.post("/sessions", v)} />}
    </div>
  );
}
