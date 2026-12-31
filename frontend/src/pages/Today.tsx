import { ChevronLeft, ChevronRight, Download, Plus, RefreshCw } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { TaskItem } from "../components/TaskItem";
import { attempt, Badge, Bar, Card, Empty, ErrorBox, FormModal, Loading, PageHeader } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api, query } from "../services/api";
import type { Plan, Task } from "../types";
import { addDays, niceDate } from "../utils/format";

const GROUPS: [string, string][] = [
  ["dsa", "DSA"], ["core", "Core CS"], ["interview", "Interview preparation"], ["revision", "Revision"],
  ["sql", "SQL practice"], ["advanced", "Optional advanced"], ["assessment", "Weekly revision and assessment"], ["custom", "My tasks"],
];

interface DayData { date: string; day: number; plan: Plan; overdue: number; tasks: Task[] }
interface DaySummary { date: string; day: number; total: number; done: number; topics: string[]; review: boolean }

export default function Today() {
  const [params, setParams] = useSearchParams();
  const date = params.get("date") ?? "";
  const { data, error, loading, reload } = useApi<DayData>(`/plan/day${query({ date })}`);
  const days = useApi<DaySummary[]>("/plan/days");
  const [adding, setAdding] = useState(false);
  const [showAll, setShowAll] = useState(false);
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;

  const go = (d: string) => setParams({ date: d });
  const done = data.tasks.filter((t) => t.completed).length;

  return (
    <div className="space-y-4">
      <PageHeader title={data.day >= 1 && data.day <= data.plan.duration_days ? `Day ${data.day}` : "Daily tracker"}
        subtitle={`${niceDate(data.date, true)} · ${done}/${data.tasks.length} done`}>
        <button className="btn !p-2" aria-label="Previous day" onClick={() => go(addDays(data.date, -1))}><ChevronLeft size={16} /></button>
        <input type="date" aria-label="Choose date" className="input !w-auto" value={data.date} onChange={(e) => e.target.value && go(e.target.value)} />
        <button className="btn !p-2" aria-label="Next day" onClick={() => go(addDays(data.date, 1))}><ChevronRight size={16} /></button>
        <button className="btn" onClick={() => setAdding(true)}><Plus size={14} />Task</button>
        <a className="btn" href="/api/export/roadmap.csv"><Download size={14} />Roadmap CSV</a>
      </PageHeader>
      {data.overdue > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
          <span>{data.overdue} planned task(s) from earlier days are unfinished.</span>
          <button className="btn" onClick={() => confirm("Spread unfinished work across the remaining days? Completed work is kept.") &&
            attempt(api.post("/plan/redistribute"))}><RefreshCw size={14} />Redistribute</button>
        </div>
      )}
      <Bar value={data.tasks.length ? (100 * done) / data.tasks.length : 0} />
      {data.tasks.length === 0 && <Card><Empty>Nothing scheduled for this date. Add your own task, or pick a day below.</Empty></Card>}
      {GROUPS.map(([category, label]) => {
        const tasks = data.tasks.filter((t) => t.category === category);
        return tasks.length ? <Card key={category} title={label}><ul>{tasks.map((t) => <TaskItem key={t.id} task={t} />)}</ul></Card> : null;
      })}

      <Card title="Full roadmap" action={<button className="btn" onClick={() => setShowAll(!showAll)}>{showAll ? "Hide" : "Show all days"}</button>}>
        {showAll ? (
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {days.data?.map((d) => (
              <button key={d.date} onClick={() => { go(d.date); window.scrollTo(0, 0); }}
                className={`cursor-pointer rounded-lg border p-2 text-left text-sm ${d.date === data.date ? "border-accent" : "border-line"}`}>
                <div className="flex justify-between"><b>Day {d.day}</b><span className="text-muted">{niceDate(d.date)}</span></div>
                <div className="truncate text-xs text-muted">{d.topics.join(", ") || (d.review ? "Revision and assessment" : "Theory and tasks")}</div>
                <div className="mt-1 flex items-center gap-2"><div className="flex-1"><Bar value={(100 * d.done) / d.total} /></div><span className="text-xs">{d.done}/{d.total}</span>{d.review && <Badge tone="amber" label="Review" />}</div>
              </button>
            ))}
          </div>
        ) : <p className="text-sm text-muted">Trees first, then Dynamic Programming, then Graphs, followed by the remaining topics in your order.</p>}
      </Card>
      {adding && <FormModal title="New task" onClose={() => setAdding(false)} initial={{ date: data.date }}
        fields={[{ name: "title", label: "Task", required: true }, { name: "date", label: "Date", type: "date", required: true }]}
        onSubmit={(v) => api.post("/tasks", v)} />}
    </div>
  );
}
