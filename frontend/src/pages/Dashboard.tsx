import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { Chart, Heatmap } from "../components/charts";
import { useOpenQuestion } from "../components/QuestionDrawer";
import { TaskItem } from "../components/TaskItem";
import { attempt, Bar, Card, Empty, ErrorBox, Loading, PageHeader, Ring, Stat } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Member, Plan, Task } from "../types";
import { duration, isoDate, niceDate } from "../utils/format";

interface Data {
  plan: Plan; areas: Record<string, string>; me: Member; members: Member[]; group_size: number; today_tasks: Task[]; due_revisions: number;
  upcoming_revision: { question_id: number; title: string; due_date: string }[];
  weak_topics: { topic: string; confidence: number; needs_practice: number }[];
  topic_chart: { topic: string; completion: number; mastery: number }[];
  weekly_chart: { date: string; minutes: number; solved: number; revised: number }[];
  heatmap: { date: string; count: number }[];
  timeline: { at: string; type: string; label: string }[];
  upcoming: { date: string; kind: string; title: string }[];
  next_task: { question_id: number; title: string; reason: string } | null;
}

export default function Dashboard() {
  const { data, error, loading, reload } = useApi<Data>("/dashboard");
  const open = useOpenQuestion();
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  const { plan, me, members } = data;
  const team = members.reduce((sum, m) => sum + m.completion.overall, 0) / members.length;

  return (
    <div className="space-y-4">
      <PageHeader title={`Hi ${me.name}`} subtitle={plan.started
        ? `Day ${plan.current_day} of ${plan.duration_days} · ${plan.days_remaining} days to ${niceDate(plan.target_date, true)}`
        : `Your ${plan.duration_days}-day plan starts in ${plan.days_until_start} days, on ${niceDate(plan.start_date, true)}`}>
        {!plan.started && (
          <button className="btn" onClick={() => confirm("Move your plan so that Day 1 is today?") &&
            attempt(api.put("/plan", { start_date: isoDate(), duration_days: plan.duration_days }))}>Start today instead</button>
        )}
      </PageHeader>
      {error && <ErrorBox message={error} retry={reload} />}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Solved today" value={me.solved.today} hint={`${data.due_revisions} revision(s) due`} />
        <Stat label="DSA solved" value={`${me.solved.total}/${me.solved.available}`} hint={`E ${me.solved.easy} · M ${me.solved.medium} · H ${me.solved.hard}`} />
        <Stat label="Current streak" value={`${me.streak} day${me.streak === 1 ? "" : "s"}`} hint={`${me.consistency}% weekly consistency`} />
        <Stat label="Study time" value={duration(me.total_minutes)} hint={`${duration(me.week.minutes)} this week`} />
      </div>

      {data.next_task && (
        <button onClick={() => open(data.next_task!.question_id)} className="flex w-full cursor-pointer items-center gap-3 rounded-xl border border-accent/40 bg-panel p-3 text-left text-sm">
          <ArrowRight size={16} className="text-accent" />
          <span><b>Next: {data.next_task.title}</b> <span className="text-muted">· {data.next_task.reason}</span></span>
        </button>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2" title={plan.started ? "Today's tasks" : "Day 1 preview"} action={<Link className="text-sm text-accent" to="/today">Open tracker</Link>}>
          {data.today_tasks.length ? <ul>{data.today_tasks.map((t) => <TaskItem key={t.id} task={t} compact />)}</ul> : <Empty>No tasks scheduled today.</Empty>}
        </Card>
        <Card title="My completion" action={<span className="text-xs text-muted">Must Do + Important</span>}>
          <div className="grid grid-cols-3 gap-2">
            <Ring size={84} value={me.completion.overall} label="Overall" />
            {Object.entries(data.areas).map(([key, label]) => <Ring key={key} size={84} value={me.completion[key]} label={label} />)}
          </div>
        </Card>
      </div>

      {data.group_size > members.length ? (
        <Card title="Group"><p className="text-sm">{data.group_size} students are competing. <Link className="text-accent" to="/team">Open the leaderboard</Link></p></Card>
      ) : <Card title="Side by side" action={<span className="text-xs text-muted">Team progress {team.toFixed(1)}%</span>}>
        <div className="grid gap-6 sm:grid-cols-2">
          {members.map((m, i) => (
            <div key={m.id}>
              <div className="mb-2 flex justify-between text-sm font-semibold"><span>{m.name}</span><span>Readiness {m.readiness}%</span></div>
              {Object.entries(data.areas).map(([key, label]) => (
                <div key={key} className="mb-1.5 grid grid-cols-[7rem_1fr_3rem] items-center gap-2 text-xs">
                  <span className="text-muted">{label}</span><Bar value={m.completion[key]} color={`var(--s${(i % 3) + 1})`} /><span className="text-right tabular-nums">{m.completion[key]}%</span>
                </div>
              ))}
            </div>
          ))}
        </div>
        {members.length < 2 && <p className="mt-3 text-sm text-muted">Invite your group from <Link className="text-accent" to="/settings">Settings</Link> to compare progress.</p>}
      </Card>}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Study minutes, last 14 days"><Chart data={data.weekly_chart} x="date" dates series={[{ key: "minutes", name: "Minutes" }]} /></Card>
        <Card title="Problems solved and revised"><Chart data={data.weekly_chart} x="date" dates series={[{ key: "solved", name: "Solved" }, { key: "revised", name: "Revised" }]} /></Card>
      </div>
      <Card title="DSA topics: completion and mastery (%)">
        <Chart vertical height={520} data={data.topic_chart} x="topic" series={[{ key: "completion", name: "Completion" }, { key: "mastery", name: "Mastery" }]} />
      </Card>
      <Card title="Activity, last 18 weeks"><Heatmap data={data.heatmap} /></Card>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Card title="Upcoming revision">
          {data.upcoming_revision.length ? data.upcoming_revision.map((r, i) => (
            <button key={i} onClick={() => open(r.question_id)} className="flex w-full cursor-pointer justify-between gap-2 py-1 text-left text-sm">
              <span className="truncate">{r.title}</span><span className="shrink-0 text-muted">{niceDate(r.due_date)}</span>
            </button>
          )) : <Empty>Complete a question to schedule revisions.</Empty>}
        </Card>
        <Card title="Weak topics">
          {data.weak_topics.length ? data.weak_topics.map((t) => (
            <div key={t.topic} className="py-1 text-sm">{t.topic} <span className="text-muted">· confidence {t.confidence}/5</span></div>
          )) : <Empty>No weak topics detected yet.</Empty>}
        </Card>
        <Card title="Assessments and interviews">
          {data.upcoming.length ? data.upcoming.map((e, i) => (
            <div key={i} className="flex justify-between gap-2 py-1 text-sm"><span>{e.title}</span><span className="shrink-0 text-muted">{niceDate(e.date)}</span></div>
          )) : <Empty>Nothing in the next 30 days.</Empty>}
        </Card>
        <Card title="Recent activity">
          {data.timeline.length ? data.timeline.map((e, i) => (
            <div key={i} className="py-1 text-sm"><div className="truncate">{e.label}</div><div className="text-xs text-muted">{niceDate(e.at)} · {e.type}</div></div>
          )) : <Empty>Your activity will show up here.</Empty>}
        </Card>
      </div>
    </div>
  );
}
