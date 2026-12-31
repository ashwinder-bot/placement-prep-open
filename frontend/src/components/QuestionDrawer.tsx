import { ExternalLink, Play, Trash2 } from "lucide-react";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Outcome, Progress, Question, Status } from "../types";
import { duration, niceDate, titleCase } from "../utils/format";
import { mistakeFields, noteFields } from "./forms";
import { attempt, Badge, ErrorBox, FormModal, Loading, Overlay, Select, Stars } from "./ui";

interface Detail extends Question {
  progress: Progress; time_spent: number; revision_state: string; company_ids: number[];
  schedule: { due_date: string; status: string; interval_days: number }[];
  attempts: { id: number; outcome: string; confidence: number; created_at: string }[];
  members: { id: number; name: string; status: Status }[];
  notes: { id: number; title: string; body: string; author: string; kind: string }[];
  mistakes: { id: number; mistake: string; mistake_type: string }[];
}

const OUTCOMES: [Outcome, string][] = [
  ["independent", "Solved independently"], ["hint", "Solved with hint"], ["solution", "After seeing solution"],
  ["need_practice", "Need more practice"], ["mastered", "Mastered"],
];

const Context = createContext<(id: number) => void>(() => {});
export const useOpenQuestion = () => useContext(Context);

export function QuestionDrawerProvider({ children }: { children: ReactNode }) {
  const [id, setId] = useState<number | null>(null);
  const close = useCallback(() => setId(null), []);
  return (
    <Context.Provider value={setId}>
      {children}
      {id !== null && <QuestionDrawer key={id} id={id} onClose={close} />}
    </Context.Provider>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-5">
      <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted">{title}</h3>
      {children}
    </section>
  );
}

function List({ items }: { items: string[] }) {
  return <ul className="list-disc space-y-1 pl-5 text-sm">{items.map((i) => <li key={i}>{i}</li>)}</ul>;
}

function Content({ q }: { q: Detail }) {
  const d = q.details ?? {};
  const [showHint, setShowHint] = useState(false);
  return (
    <>
      {d.explanation && <Section title="Explanation"><p className="whitespace-pre-wrap text-sm">{d.explanation}</p></Section>}
      {d.interview && (
        <Section title="Interview questions">
          {d.interview.map((i) => (
            <details key={i.q} className="rounded-lg border border-line p-2 text-sm">
              <summary className="cursor-pointer font-medium">{i.q}</summary>
              <p className="mt-2 whitespace-pre-wrap text-muted">{i.a}</p>
            </details>
          ))}
        </Section>
      )}
      {d.functional && <>
        <Section title="Functional requirements"><List items={d.functional} /></Section>
        <Section title="Non-functional requirements"><List items={d.non_functional!} /></Section>
        <details className="mt-5 rounded-lg border border-line p-3 text-sm">
          <summary className="cursor-pointer font-medium">Reference design (try your own first)</summary>
          <Section title="Architecture"><p>{d.architecture}</p></Section>
          <Section title="Database schema"><p className="font-mono text-xs">{d.database}</p></Section>
          <Section title="API design"><List items={d.api!} /></Section>
          <Section title="Scaling"><p>{d.scaling}</p></Section>
          <Section title="Trade-offs"><p>{d.tradeoffs}</p></Section>
        </details>
        <Section title="Interview follow-ups"><List items={d.followups!} /></Section>
      </>}
      {q.hint && (
        <Section title="Approach">
          <button className="btn" onClick={() => setShowHint(!showHint)}>{showHint ? "Hide hint" : "Show hint"}</button>
          {showHint && <p className="mt-2 text-sm">{q.hint} <span className="text-muted">Time {q.time_complexity}, space {q.space_complexity}.</span></p>}
        </Section>
      )}
    </>
  );
}

function QuestionDrawer({ id, onClose }: { id: number; onClose: () => void }) {
  const { data: q, error, loading, reload } = useApi<Detail>(`/questions/${id}`);
  const companies = useApi<{ id: number; name: string }[]>("/companies");
  const [notes, setNotes] = useState("");
  const [minutes, setMinutes] = useState("");
  const [form, setForm] = useState<"mistake" | "note" | null>(null);
  const [confidence, setConfidence] = useState(0);

  useEffect(() => { if (q) setNotes(q.progress.notes); }, [q?.progress.notes]);
  useEffect(() => { if (q) setMinutes(String(q.time_spent)); }, [q?.time_spent]);
  useEffect(() => { if (q) setConfidence(q.progress.confidence); }, [q?.progress.confidence]);

  if (!q) return <Overlay side title="Question" onClose={onClose}>{loading ? <Loading /> : <ErrorBox message={error} retry={reload} />}</Overlay>;

  const p = q.progress;
  const save = (body: object) => attempt(api.patch(`/questions/${id}/progress`, body));
  const done = p.completed_at !== null;

  return (
    <>
      <Overlay side title={q.title} onClose={onClose}>
        <div className="flex flex-wrap items-center gap-2">
          <Badge value={q.difficulty} /><Badge value={q.priority} />
          {q.revision_state !== "none" && <Badge value={q.revision_state} />}
          {q.premium && <Badge tone="amber" label="LeetCode Premium" />}
          <span className="text-xs text-muted">{q.code} · {q.topic} · {q.subtopic}{q.pattern && ` · ${q.pattern}`} · ~{q.est_minutes}m</span>
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {q.url && <a className="btn btn-primary" href={q.url} target="_blank" rel="noopener noreferrer"><ExternalLink size={14} />Open {q.lc_number ? `LeetCode ${q.lc_number}` : q.source || "resource"}</a>}
          <button className="btn" onClick={() => attempt(api.post("/sessions/start", { question_id: id }))}><Play size={14} />Start timer</button>
          {q.custom && <button className="btn btn-danger" onClick={async () => { if (confirm("Delete this custom question?") && await attempt(api.del(`/questions/${id}`))) onClose(); }}><Trash2 size={14} />Delete</button>}
        </div>

        <Content q={q} />

        <Section title="My progress">
          <div className="grid grid-cols-2 gap-3 text-sm">
            <label>Status
              <div><Select label="Status" value={p.status} onChange={(status) => save({ status })} options={["not_started", "in_progress", "completed", "needs_practice"]} /></div>
            </label>
            <label>Difficulty I felt
              <div><Select label="Difficulty experienced" value={String(p.difficulty_experienced ?? "")} all="Not rated" onChange={(v) => save({ difficulty_experienced: v ? Number(v) : null })} options={[["1", "1 - trivial"], ["2", "2"], ["3", "3"], ["4", "4"], ["5", "5 - very hard"]]} /></div>
            </label>
            <div>Confidence<Stars label="Confidence" value={p.confidence} onChange={(v) => save({ confidence: v })} /></div>
            <label>Time spent (min) <span className="text-muted">total {duration(q.time_spent)}</span>
              <div className="flex gap-1">
                <input className="input" type="number" min={0} max={6000} value={minutes} onChange={(e) => setMinutes(e.target.value)} />
                <button className="btn" disabled={minutes === "" || Number(minutes) === q.time_spent} onClick={() => save({ time_spent: Number(minutes) })}>Set</button>
              </div>
            </label>
          </div>
          <label className="mt-3 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={p.marked_revision} onChange={(e) => save({ marked_revision: e.target.checked })} />Mark for revision
          </label>
          <textarea className="input mt-2 min-h-20" placeholder="My private notes on this item" value={notes} onChange={(e) => setNotes(e.target.value)} />
          <button className="btn mt-1" disabled={notes === p.notes} onClick={() => save({ notes })}>Save notes</button>
        </Section>

        <Section title={done ? "Record how this attempt went" : "How did you solve it? (marks it complete)"}>
          {done && <div className="mb-2 flex items-center gap-2 text-sm">Confidence this time <Stars label="Attempt confidence" value={confidence} onChange={setConfidence} /></div>}
          <div className="flex flex-wrap gap-1.5">
            {OUTCOMES.map(([outcome, label]) => (
              <button key={outcome} className={`btn ${p.outcome === outcome ? "!border-accent text-accent" : ""}`}
                onClick={() => done
                  ? attempt(api.post(`/revisions/${id}/attempt`, { outcome, confidence }))
                  : save({ outcome })}>
                {label}
              </button>
            ))}
          </div>
          {q.schedule.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {q.schedule.map((s, i) => <Badge key={i} tone={s.status === "done" ? "green" : "gray"} label={`${niceDate(s.due_date)}${s.status === "done" ? " ✓" : ""}`} />)}
            </div>
          )}
          {q.attempts.length > 0 && (
            <ul className="mt-2 space-y-1 text-xs text-muted">
              {q.attempts.slice(0, 6).map((a) => <li key={a.id}>{niceDate(a.created_at)}: {titleCase(a.outcome)} (confidence {a.confidence}/5)</li>)}
            </ul>
          )}
        </Section>

        <Section title="Team">
          <div className="flex flex-wrap gap-3 text-sm">
            {q.members.map((m) => <span key={m.id}>{m.name} <Badge value={m.status} /></span>)}
          </div>
        </Section>

        <Section title="Seen in a company's test or interview? Tag it">
          <div className="flex flex-wrap gap-1.5">
            {q.company_ids.map((cid) => (
              <button key={cid} className="btn" title="Remove tag" onClick={() => attempt(api.put(`/questions/${id}/companies/${cid}`))}>
                {companies.data?.find((c) => c.id === cid)?.name ?? "Company"} ×
              </button>
            ))}
            <Select label="Add company tag" value="" all="Add tag..." onChange={(v) => v && attempt(api.put(`/questions/${id}/companies/${v}`))}
              options={(companies.data ?? []).filter((c) => !q.company_ids.includes(c.id)).map((c) => [c.id, c.name])} />
          </div>
        </Section>

        <Section title="Notes and explanations">
          {q.notes.map((n) => (
            <div key={n.id} className="mb-2 rounded-lg border border-line p-2 text-sm">
              <div className="font-medium">{n.title} <span className="text-xs text-muted">· {n.author} · {n.kind}</span></div>
              <p className="whitespace-pre-wrap text-muted">{n.body}</p>
            </div>
          ))}
          {q.mistakes.map((m) => <div key={m.id} className="mb-2 rounded-lg bg-rose-500/8 p-2 text-sm"><b>{titleCase(m.mistake_type)}:</b> {m.mistake}</div>)}
          <div className="flex gap-2">
            <button className="btn" onClick={() => setForm("note")}>Add note</button>
            <button className="btn" onClick={() => setForm("mistake")}>Log a mistake</button>
          </div>
        </Section>
      </Overlay>
      {form === "mistake" && <FormModal title="Log a mistake" fields={mistakeFields} initial={{ pattern: q.pattern }} onClose={() => setForm(null)}
        onSubmit={(v) => api.post("/mistakes", { ...v, question_id: id })} />}
      {form === "note" && <FormModal title="New note" fields={noteFields} onClose={() => setForm(null)}
        onSubmit={(v) => api.post("/notes", { ...v, question_id: id })} />}
    </>
  );
}
