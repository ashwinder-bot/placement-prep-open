import { Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Chart } from "../components/charts";
import { attempt, Badge, Card, Empty, ErrorBox, FormModal, Loading, PageHeader, type Field } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Team, User } from "../types";
import { isoDate, niceDate } from "../utils/format";

type Row = Record<string, any>;
const SCORES: [string, string][] = [["correctness", "Correctness"], ["communication", "Communication"], ["problem_solving", "Problem solving"], ["time_complexity", "Time complexity"], ["code_quality", "Code quality"], ["confidence", "Confidence"]];
const AREAS = ["DSA", "OOP", "OS", "DBMS", "CN", "SQL", "System Design", "AI/ML", "HR"];

export default function Mocks({ me }: { me: User }) {
  const mocks = useApi<Row[]>("/mocks");
  const team = useApi<Team>("/team");
  const [form, setForm] = useState<Row | null>(null);
  const members = team.data?.members ?? [];
  const partner = members.find((m) => m.id !== me.id);
  const rows = mocks.data ?? [];

  const fields: Field[] = [
    { name: "interviewer_id", label: "Interviewer", type: "select", options: members.map((m) => [m.id, m.name]) },
    { name: "candidate_id", label: "Candidate", type: "select", options: members.map((m) => [m.id, m.name]) },
    { name: "area", label: "Area", type: "select", options: AREAS.map((a): [string, string] => [a, a]) },
    { name: "date", label: "Date", type: "date", required: true },
    { name: "questions_asked", label: "Questions asked", type: "textarea", required: true },
    ...SCORES.map(([name, label]): Field => ({ name, label: `${label} (1-10)`, type: "number", min: 1, max: 10, required: true })),
    { name: "feedback", label: "Feedback", type: "textarea" }, { name: "improvements", label: "Areas for improvement", type: "textarea" },
  ];
  // One chart line per candidate, oldest first.
  const trend = [...rows].reverse().map((r) => ({ date: r.date, [r.candidate]: r.overall }));
  const candidates = [...new Set(rows.map((r) => r.candidate as string))];

  return (
    <div className="space-y-4">
      <PageHeader title="Mock Tests & Interviews" subtitle="Interview each other and record honest scores. Timed tests are under Online Assessments.">
        <button className="btn" disabled={!partner} onClick={() => setForm({ interviewer_id: me.id, candidate_id: partner!.id, date: isoDate() })}><Plus size={14} />Record interview</button>
      </PageHeader>
      {team.data && !partner && <Card><Empty>Someone else needs to join your group before you can record mock interviews. The invite code is in Settings.</Empty></Card>}
      {rows.length > 1 && <Card title="Overall score trend (out of 10)"><Chart line dates x="date" data={trend} series={candidates.map((c) => ({ key: c, name: c }))} /></Card>}
      {mocks.error && <ErrorBox message={mocks.error} retry={mocks.reload} />}
      {mocks.loading ? <Loading /> : rows.length === 0 ? <Card><Empty>No mock interviews yet.</Empty></Card> : rows.map((r) => (
        <Card key={r.id} title={`${r.area}: ${r.interviewer} interviewed ${r.candidate}`} action={r.editable && (
          <div className="flex gap-1">
            <button className="btn !p-1.5" aria-label="Edit" onClick={() => setForm(r)}><Pencil size={14} /></button>
            <button className="btn btn-danger !p-1.5" aria-label="Delete" onClick={() => confirm("Delete this record?") && attempt(api.del(`/mocks/${r.id}`))}><Trash2 size={14} /></button>
          </div>
        )}>
          <div className="space-y-1 text-sm">
            <div className="flex flex-wrap gap-1.5"><Badge tone="violet" label={`Overall ${r.overall}/10`} />{SCORES.map(([k, l]) => <Badge key={k} label={`${l} ${r[k]}`} />)}<span className="text-xs text-muted">{niceDate(r.date, true)}</span></div>
            <p className="whitespace-pre-wrap"><b>Questions:</b> {r.questions_asked}</p>
            {r.feedback && <p className="whitespace-pre-wrap"><b>Feedback:</b> {r.feedback}</p>}
            {r.improvements && <p className="whitespace-pre-wrap"><b>Improve:</b> {r.improvements}</p>}
          </div>
        </Card>
      ))}
      {form && <FormModal title={form.id ? "Edit interview" : "Record interview"} fields={fields} initial={form} onClose={() => setForm(null)}
        onSubmit={(v) => {
          const body = { ...v, interviewer_id: Number(v.interviewer_id), candidate_id: Number(v.candidate_id) };
          return form.id ? api.put(`/mocks/${form.id}`, body) : api.post("/mocks", body);
        }} />}
    </div>
  );
}
