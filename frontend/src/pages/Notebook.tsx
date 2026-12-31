import { Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { MISTAKE_TYPES, mistakeFields, noteFields } from "../components/forms";
import { useOpenQuestion } from "../components/QuestionDrawer";
import { attempt, Badge, Card, Empty, ErrorBox, FormModal, Loading, PageHeader, Select } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api, query } from "../services/api";
import { niceDate, titleCase } from "../utils/format";

type Row = Record<string, any>;
interface Mistakes { items: Row[]; repeated_types: { name: string; count: number }[]; weak_patterns: { name: string; count: number }[] }

export default function Notebook() {
  const [tab, setTab] = useState<"mistakes" | "notes">("mistakes");
  const [search, setSearch] = useState("");
  const [type, setType] = useState("");
  const [form, setForm] = useState<Row | null>(null);
  const mistakes = useApi<Mistakes>(`/mistakes${query({ search, mistake_type: type })}`);
  const notes = useApi<Row[]>(`/notes${query({ search })}`);
  const open = useOpenQuestion();
  const isMistake = tab === "mistakes";
  const list = isMistake ? mistakes : notes;
  const base = isMistake ? "/mistakes" : "/notes";
  const rows: Row[] = (isMistake ? mistakes.data?.items : notes.data) ?? [];

  return (
    <div className="space-y-4">
      <PageHeader title="Notes & Mistake Notebook" subtitle="Mistakes are private to you. Notes can be shared with your group.">
        <button className="btn" onClick={() => setForm({})}><Plus size={14} />{isMistake ? "Mistake" : "Note"}</button>
      </PageHeader>
      <div className="flex flex-wrap gap-2">
        {(["mistakes", "notes"] as const).map((t) => <button key={t} className={`btn ${tab === t ? "btn-primary" : ""}`} onClick={() => setTab(t)}>{titleCase(t)}</button>)}
        <input className="input !w-56" placeholder="Search" aria-label="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
        {isMistake && <Select label="Type" value={type} onChange={setType} all="All types" options={MISTAKE_TYPES} />}
      </div>
      {isMistake && !!mistakes.data && (mistakes.data.repeated_types.length > 0 || mistakes.data.weak_patterns.length > 0) && (
        <Card title="Repeated mistakes and weak patterns">
          <div className="flex flex-wrap gap-2">
            {mistakes.data.repeated_types.map((t) => <Badge key={t.name} tone="red" label={`${titleCase(t.name)} × ${t.count}`} />)}
            {mistakes.data.weak_patterns.map((t) => <Badge key={t.name} tone="amber" label={`Pattern: ${t.name} × ${t.count}`} />)}
          </div>
        </Card>
      )}
      {list.error && <ErrorBox message={list.error} retry={list.reload} />}
      {list.loading ? <Loading /> : rows.length === 0 ? <Card><Empty>Nothing here yet.</Empty></Card> : rows.map((r) => (
        <Card key={r.id}
          title={isMistake ? (r.question_title || "General") : r.title}
          action={(isMistake || r.mine) && (
            <div className="flex gap-1">
              <button className="btn !p-1.5" aria-label="Edit" onClick={() => setForm(r)}><Pencil size={14} /></button>
              <button className="btn btn-danger !p-1.5" aria-label="Delete" onClick={() => confirm("Delete this entry?") && attempt(api.del(`${base}/${r.id}`))}><Trash2 size={14} /></button>
            </div>
          )}>
          <div className="space-y-1 text-sm">
            {isMistake ? <>
              <div className="flex flex-wrap gap-2"><Badge tone="red" label={titleCase(r.mistake_type)} /><span className="text-xs text-muted">{niceDate(r.created_at)} · confidence {r.confidence}/5{r.revisit_date && ` · revisit ${niceDate(r.revisit_date)}`}</span></div>
              {([["mistake", "Mistake"], ["attempted", "Attempted"], ["stuck_at", "Stuck at"], ["correct_approach", "Correct approach"], ["pattern", "Pattern"], ["complexity", "Complexity"], ["personal_notes", "Notes"]]).map(([k, label]) =>
                r[k] ? <p key={k} className="whitespace-pre-wrap"><b>{label}:</b> {r[k]}</p> : null)}
            </> : <>
              <div className="text-xs text-muted">{r.author} · {r.kind} · {r.shared ? "shared" : "private"} · {niceDate(r.updated_at)}</div>
              <p className="whitespace-pre-wrap">{r.body}</p>
            </>}
            {r.question_id && <button className="cursor-pointer text-accent" onClick={() => open(r.question_id)}>Open {r.question_title}</button>}
          </div>
        </Card>
      ))}
      {form && <FormModal title={`${form.id ? "Edit" : "New"} ${isMistake ? "mistake" : "note"}`} fields={isMistake ? mistakeFields : noteFields} initial={form} onClose={() => setForm(null)}
        onSubmit={(v) => {
          const body = { ...v, question_id: form.question_id ?? null };
          return form.id ? api.put(`${base}/${form.id}`, body) : api.post(base, body);
        }} />}
    </div>
  );
}
