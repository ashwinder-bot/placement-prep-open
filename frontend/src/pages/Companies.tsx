import { ExternalLink, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { attempt, Badge, Card, Empty, ErrorBox, FormModal, Loading, Overlay, PageHeader, Select, type Field } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { niceDate, titleCase } from "../utils/format";

interface Application { status: string; assessment_date: string | null; interview_date: string | null; notes: string; verified_info: string; verified_source: string }
interface Company { id: number; name: string; category: string; careers_url: string; custom: boolean; profile: Record<string, string>; application: Application | null; team_status: { name: string; status: string }[] }

const STATUSES = ["not_applied", "planning", "applied", "assessment", "interview", "offer", "rejected"];
const LABELS: [string, string][] = [["stages", "Typical hiring stages"], ["topics", "Preparation topics"], ["difficulty", "Coding difficulty"], ["dsa", "DSA focus"], ["cs", "CS fundamentals focus"], ["design", "System design relevance"], ["hr", "HR preparation"]];
const FIELDS: Field[] = [
  { name: "status", label: "Application status", type: "select", options: STATUSES },
  { name: "assessment_date", label: "Assessment date", type: "date" }, { name: "interview_date", label: "Interview date", type: "date" },
  { name: "notes", label: "My notes", type: "textarea" },
  { name: "verified_info", label: "Verified facts (from a job post, recruiter or placement cell)", type: "textarea" },
  { name: "verified_source", label: "Source link for those facts", type: "url" },
];
const tone = (s: string) => ({ offer: "green", rejected: "red", interview: "violet", assessment: "amber", applied: "blue" })[s] ?? "gray";

export default function Companies() {
  const { data, error, loading, reload } = useApi<Company[]>("/companies");
  const [selected, setSelected] = useState<number | null>(null);
  const [editing, setEditing] = useState(false);
  const [adding, setAdding] = useState(false);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  const company = data.find((c) => c.id === selected);
  const shown = data.filter((c) => c.name.toLowerCase().includes(search.toLowerCase()) && (!status || (c.application?.status ?? "not_applied") === status));

  return (
    <div className="space-y-4">
      <PageHeader title="Company Preparation" subtitle="Built-in profiles are general preparation advice, not verified hiring data.">
        <input className="input !w-44" placeholder="Search companies" aria-label="Search companies" value={search} onChange={(e) => setSearch(e.target.value)} />
        <Select label="Status" value={status} onChange={setStatus} all="Any status" options={STATUSES} />
        <button className="btn" onClick={() => setAdding(true)}><Plus size={14} />Company</button>
      </PageHeader>
      {shown.length === 0 && <Card><Empty>No companies match.</Empty></Card>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((c) => (
          <button key={c.id} onClick={() => setSelected(c.id)} className="cursor-pointer rounded-xl border border-line bg-panel p-3 text-left hover:border-accent">
            <div className="flex justify-between gap-2"><b>{c.name}</b><Badge tone={tone(c.application?.status ?? "")} label={titleCase(c.application?.status ?? "not_applied")} /></div>
            <div className="mt-1 text-xs text-muted">{titleCase(c.category)}{c.custom && " · added by you"}</div>
            {c.application?.assessment_date && <div className="text-xs">Assessment {niceDate(c.application.assessment_date)}</div>}
            {c.application?.interview_date && <div className="text-xs">Interview {niceDate(c.application.interview_date)}</div>}
            {c.team_status.map((t) => <div key={t.name} className="text-xs text-muted">{t.name}: {titleCase(t.status)}</div>)}
          </button>
        ))}
      </div>

      {company && (
        <Overlay side title={company.name} onClose={() => setSelected(null)}>
          <div className="flex flex-wrap gap-2">
            {company.careers_url && <a className="btn" href={company.careers_url} target="_blank" rel="noopener noreferrer"><ExternalLink size={14} />Careers page</a>}
            <button className="btn btn-primary" onClick={() => setEditing(true)}>Update my application</button>
            <Link className="btn" to="/dsa" onClick={() => setSelected(null)}>Practise questions (use the company filter)</Link>
            {company.custom && <button className="btn btn-danger" onClick={async () => { if (confirm(`Delete ${company.name}?`) && await attempt(api.del(`/companies/${company.id}`))) setSelected(null); }}><Trash2 size={14} />Delete</button>}
          </div>
          <h3 className="mt-4 text-sm font-semibold">Verified by us</h3>
          {company.application?.verified_info ? (
            <div className="rounded-lg border border-emerald-500/40 p-2 text-sm">
              <p className="whitespace-pre-wrap">{company.application.verified_info}</p>
              {company.application.verified_source ? <a className="text-accent" href={company.application.verified_source} target="_blank" rel="noopener noreferrer">Source</a> : <span className="text-muted">No source linked.</span>}
            </div>
          ) : <p className="text-sm text-muted">Nothing recorded yet.</p>}
          <h3 className="mt-4 text-sm font-semibold">General recommendation (not verified)</h3>
          {company.profile.stages ? (
            <dl className="text-sm">{LABELS.map(([key, label]) => <div key={key} className="border-b border-line py-1.5"><dt className="text-xs text-muted">{label}</dt><dd>{company.profile[key]}</dd></div>)}</dl>
          ) : <p className="text-sm text-muted">No general profile for companies you add.</p>}
          {company.application?.notes && <><h3 className="mt-4 text-sm font-semibold">My notes</h3><p className="whitespace-pre-wrap text-sm">{company.application.notes}</p></>}
        </Overlay>
      )}
      {editing && company && <FormModal title={`${company.name}: my application`} fields={FIELDS} initial={company.application ?? {}} onClose={() => setEditing(false)}
        onSubmit={(v) => api.put(`/companies/${company.id}/application`, v)} />}
      {adding && <FormModal title="Add company" onClose={() => setAdding(false)}
        fields={[{ name: "name", label: "Name", required: true }, { name: "category", label: "Type", type: "select", options: ["product", "fintech", "finance", "services", "consulting"] }, { name: "careers_url", label: "Careers page", type: "url" }]}
        onSubmit={(v) => api.post("/companies", v)} />}
    </div>
  );
}
