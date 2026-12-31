import { ChevronLeft, ChevronRight, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { attempt, Badge, Card, Empty, ErrorBox, FormModal, PageHeader, type Field } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { addDays, isoDate, niceDate, parseDate, titleCase } from "../utils/format";

type Row = Record<string, any>;
interface Data { events: Row[]; days: Record<string, { tasks: number; done: number; revisions: number; company: string[] }> }
type View = "day" | "week" | "month";

const KINDS = ["study", "assessment", "interview", "deadline", "revision", "custom"];
const FIELDS: Field[] = [
  { name: "title", label: "Title", required: true }, { name: "kind", label: "Type", type: "select", options: KINDS },
  { name: "date", label: "Date", type: "date", required: true }, { name: "time", label: "Time", type: "time" },
  { name: "notes", label: "Notes", type: "textarea" }, { name: "shared", label: "Show to my group", type: "checkbox" },
  { name: "done", label: "Done", type: "checkbox" },
];
const tone = (k: string) => ({ assessment: "amber", interview: "violet", deadline: "red", study: "blue" })[k] ?? "gray";

function range(view: View, anchor: string): [string, string] {
  if (view === "day") return [anchor, anchor];
  const d = parseDate(anchor);
  const monday = (date: string) => addDays(date, -((parseDate(date).getDay() + 6) % 7));
  if (view === "week") return [monday(anchor), addDays(monday(anchor), 6)];
  const first = isoDate(new Date(d.getFullYear(), d.getMonth(), 1));
  const last = isoDate(new Date(d.getFullYear(), d.getMonth() + 1, 0));
  return [monday(first), addDays(monday(last), 6)];
}

export default function CalendarPage() {
  const [view, setView] = useState<View>("month");
  const [anchor, setAnchor] = useState(isoDate());
  const [form, setForm] = useState<Row | null>(null);
  const [start, end] = range(view, anchor);
  const { data, error, reload } = useApi<Data>(`/calendar?start=${start}&end=${end}`);

  function move(step: number) {
    if (view !== "month") return setAnchor(addDays(anchor, step * (view === "week" ? 7 : 1)));
    const d = parseDate(anchor);
    setAnchor(isoDate(new Date(d.getFullYear(), d.getMonth() + step, 1)));
  }
  const dates: string[] = [];
  for (let d = start; d <= end; d = addDays(d, 1)) dates.push(d);
  const events = data?.events ?? [];
  const heading = view === "month" ? parseDate(anchor).toLocaleDateString("en-GB", { month: "long", year: "numeric" })
    : view === "week" ? `${niceDate(start)} – ${niceDate(end, true)}` : niceDate(anchor, true);

  return (
    <div className="space-y-4">
      <PageHeader title="Calendar & Study Planner" subtitle={heading}>
        {(["day", "week", "month"] as View[]).map((v) => <button key={v} className={`btn ${view === v ? "btn-primary" : ""}`} onClick={() => setView(v)}>{titleCase(v)}</button>)}
        <button className="btn !p-2" aria-label="Previous" onClick={() => move(-1)}><ChevronLeft size={16} /></button>
        <button className="btn" onClick={() => setAnchor(isoDate())}>Today</button>
        <button className="btn !p-2" aria-label="Next" onClick={() => move(1)}><ChevronRight size={16} /></button>
        <button className="btn" onClick={() => setForm({ date: anchor, kind: "study" })}><Plus size={14} />Schedule</button>
      </PageHeader>
      {error && <ErrorBox message={error} retry={reload} />}

      {view !== "day" && (
        <div className="grid grid-cols-7 overflow-hidden rounded-xl border border-line bg-panel text-xs">
          {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d) => <div key={d} className="border-b border-line p-1.5 text-center text-muted">{d}</div>)}
          {dates.map((date) => {
            const info = data?.days[date];
            const outside = view === "month" && date.slice(0, 7) !== anchor.slice(0, 7);
            return (
              <button key={date} aria-label={`Open ${niceDate(date, true)}`} onClick={() => { setAnchor(date); setView("day"); }}
                className={`min-w-0 cursor-pointer border-b border-r border-line p-1 text-left hover:bg-soft ${view === "week" ? "min-h-40" : "min-h-20"} ${outside ? "opacity-40" : ""}`}>
                <div className={`mb-0.5 inline-block rounded px-1 ${date === isoDate() ? "bg-accent text-white" : ""}`}>{parseDate(date).getDate()}</div>
                {info?.tasks ? <div className="truncate text-muted">{info.done}/{info.tasks} tasks</div> : null}
                {info?.revisions ? <div className="truncate text-amber-600">{info.revisions} revise</div> : null}
                {info?.company.map((c) => <div key={c} className="truncate text-violet-500">{c}</div>)}
                {events.filter((e) => e.date === date).map((e) => <div key={e.id} className="truncate text-accent">{e.time} {e.title}</div>)}
              </button>
            );
          })}
        </div>
      )}

      {view === "day" && data?.days[anchor] && (
        <Card title="Plan for this day" action={<Link className="text-sm text-accent" to={`/today?date=${anchor}`}>Open in tracker</Link>}>
          <p className="text-sm">{data.days[anchor].done}/{data.days[anchor].tasks} tasks done · {data.days[anchor].revisions} revision(s) scheduled</p>
          {data.days[anchor].company.map((c) => <p key={c} className="text-sm">{c}</p>)}
        </Card>
      )}
      <Card title="Scheduled events">
        {events.length === 0 ? <Empty>No events in this period.</Empty> : events.map((e) => (
          <div key={e.id} className="flex flex-wrap items-center gap-2 border-b border-line py-2 text-sm last:border-0">
            <Badge tone={tone(e.kind)} label={titleCase(e.kind)} />
            <span className={`flex-1 ${e.done ? "text-muted line-through" : ""}`}>{e.title} <span className="text-muted">· {niceDate(e.date)} {e.time}{!e.mine && ` · ${e.owner}`}</span></span>
            {e.mine && <>
              <button className="btn !py-1" onClick={() => setForm(e)}>Edit</button>
              <button className="btn btn-danger !p-1.5" aria-label="Delete event" onClick={() => confirm("Delete this event?") && attempt(api.del(`/events/${e.id}`))}><Trash2 size={14} /></button>
            </>}
          </div>
        ))}
      </Card>
      {form && <FormModal title={form.id ? "Edit event" : "Schedule"} fields={FIELDS} initial={form} onClose={() => setForm(null)}
        onSubmit={(v) => {
          const body = { ...v, company_id: form.company_id ?? null };
          return form.id ? api.put(`/events/${form.id}`, body) : api.post("/events", body);
        }} />}
    </div>
  );
}
