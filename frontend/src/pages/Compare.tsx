import { Trophy } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Chart } from "../components/charts";
import { attempt, Bar, Card, Empty, ErrorBox, Loading, PageHeader, Select, Stat } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Member } from "../types";
import { duration, niceDate } from "../utils/format";

interface Data {
  members: (Member & { points: number; week_points: number; due_revisions: number; solved_only: number })[];
  combined: { solved_by_all: number; solved_by_any: number; pending: number; total: number; week_solved: number; week_hours: number };
  targets: { questions: number; hours: number };
  topics: { topic: string; track: string; values: Record<string, { completion: number; mastery: number }> }[];
  leaderboard: { id: number; name: string; points: number; week_points: number; streak: number; week_solved: number }[];
}
interface Sessions { items: { id: number; user: string; mine: boolean; joined: boolean; label: string; minutes: number; started_at: string; shared: boolean }[] }

export default function Compare() {
  const { data, error, loading, reload } = useApi<Data>("/team/compare");
  const sessions = useApi<Sessions>("/sessions");
  const [track, setTrack] = useState("dsa");
  const [metric, setMetric] = useState<"completion" | "mastery">("completion");
  const [period, setPeriod] = useState<"week_points" | "points">("week_points");
  const me = useApi<{ id: number }>("/auth/me");
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  const c = data.combined;
  // With many students, compare yourself with the group average; otherwise show everyone.
  const large = data.members.length > 3;
  const topicData = data.topics.filter((t) => t.track === track).map((t) => ({
    topic: t.topic,
    ...(large
      ? { mine: t.values[me.data?.id ?? 0]?.[metric] ?? 0,
          average: Math.round(data.members.reduce((sum, m) => sum + (t.values[m.id]?.[metric] ?? 0), 0) / data.members.length) }
      : Object.fromEntries(data.members.map((m) => [m.name, t.values[m.id]?.[metric] ?? 0]))),
  }));
  const ranked = [...data.leaderboard].sort((a, b) => b[period] - a[period]);
  const shared = (sessions.data?.items ?? []).filter((s) => s.shared);

  return (
    <div className="space-y-4">
      <PageHeader title="Leaderboard" subtitle="Points come from mastery, successful revisions and timed practice tests. Solving is self-reported, so play fair." />
      {data.members.length < 2 && <Card><Empty>Only you are in this group. Share the invite code from <Link className="text-accent" to="/settings">Settings</Link>.</Empty></Card>}
      <Card title={<span className="flex items-center gap-2"><Trophy size={15} />Rankings</span>}
        action={<Select label="Period" value={period} onChange={(v) => setPeriod(v as "points")} options={[["week_points", "Last 7 days"], ["points", "All time"]]} />}>
        <div className="overflow-x-auto"><table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-muted"><th className="py-1">Rank</th><th>Student</th><th>Points</th><th>Solved this week</th><th>Streak</th></tr></thead>
          <tbody>
            {ranked.map((l) => (
              <tr key={l.id} className={`border-t border-line ${l.id === me.data?.id ? "bg-soft font-medium" : ""}`}>
                <td className="py-1.5 tabular-nums">{1 + ranked.filter((o) => o[period] > l[period]).length}</td>
                <td>{l.name}</td><td className="tabular-nums">{l[period]}</td><td className="tabular-nums">{l.week_solved}</td><td className="tabular-nums">{l.streak}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </Card>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Solved by everyone" value={c.solved_by_all} />
        <Stat label="Solved by some" value={c.solved_by_any - c.solved_by_all} />
        <Stat label="Combined unique solved" value={c.solved_by_any} hint={`of ${c.total} coding and SQL`} />
        <Stat label="Pending for everyone" value={c.pending} />
      </div>
      {!large && <>
      <Card title="Weekly targets (per student)">
        {data.members.map((m, i) => (
          <div key={m.id} className="mb-3 grid gap-2 text-sm sm:grid-cols-[8rem_1fr_1fr]">
            <b>{m.name}</b>
            <div>{m.week.solved}/{data.targets.questions} problems<Bar value={(100 * m.week.solved) / data.targets.questions} color={`var(--s${(i % 3) + 1})`} /></div>
            <div>{(m.week.minutes / 60).toFixed(1)}/{data.targets.hours} hours<Bar value={(100 * m.week.minutes) / 60 / data.targets.hours} color={`var(--s${(i % 3) + 1})`} /></div>
          </div>
        ))}
        <p className="text-xs text-muted">Team this week: {c.week_solved} problems, {c.week_hours} hours.</p>
      </Card>
        <Card title="Individual progress">
          <div className="overflow-x-auto"><table className="w-full text-sm">
            <thead><tr className="text-left text-xs text-muted"><th /> {data.members.map((m) => <th key={m.id} className="py-1">{m.name}</th>)}</tr></thead>
            <tbody>
              {([["Readiness", (m) => `${m.readiness}%`], ["Overall completion", (m) => `${m.completion.overall}%`], ["DSA solved", (m) => m.solved.total], ["Solved only by me", (m) => m.solved_only], ["Streak", (m) => m.streak], ["Active days this week", (m) => `${m.week.active_days}/7`], ["Total study time", (m) => duration(m.total_minutes)], ["Revisions due", (m) => m.due_revisions]] as [string, (m: Data["members"][number]) => React.ReactNode][]).map(([label, get]) => (
                <tr key={label} className="border-t border-line"><td className="py-1.5 text-muted">{label}</td>{data.members.map((m) => <td key={m.id} className="tabular-nums">{get(m)}</td>)}</tr>
              ))}
            </tbody>
          </table></div>
        </Card>
      </>}
      <Card title="Topic-wise comparison" action={<div className="flex gap-2">
        <Select label="Track" value={track} onChange={setTrack} options={[["dsa", "DSA"], ["cs", "Core CS"], ["sql", "SQL"], ["sysdesign", "System Design"], ["aiml", "AI/ML"], ["lang", "Languages"]]} />
        <Select label="Metric" value={metric} onChange={(v) => setMetric(v as "mastery")} options={["completion", "mastery"]} />
      </div>}>
        <Chart vertical height={Math.max(160, topicData.length * 44)} data={topicData} x="topic" series={large ? [{ key: "mine", name: "Me" }, { key: "average", name: "Group average" }] : data.members.map((m) => ({ key: m.name, name: m.name }))} />
      </Card>
      <Card title="Shared study sessions">
        {shared.length === 0 ? <Empty>Log a session with "Shared" ticked (Settings, Study log) and it appears here.</Empty> : shared.map((s) => (
          <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-1 text-sm">
            <span>{s.user} · {s.label || "Study session"} · {duration(s.minutes)} · {niceDate(s.started_at)}</span>
            {!s.mine && (s.joined ? <span className="text-muted">Logged</span> : <button className="btn !py-1" onClick={() => attempt(api.post(`/sessions/${s.id}/join`))}>I studied this too</button>)}
          </div>
        ))}
      </Card>
    </div>
  );
}
