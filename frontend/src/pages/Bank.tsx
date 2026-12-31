import { Check, ChevronLeft, ChevronRight, Download, ExternalLink, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { useOpenQuestion } from "../components/QuestionDrawer";
import { attempt, Badge, Bar, Card, Empty, ErrorBox, FormModal, Loading, PageHeader, Select } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api, query } from "../services/api";
import type { Page, Team, Topic } from "../types";

const PAGE_SIZE = 30;
const EMPTY = { search: "", topic_id: "", subtopic: "", difficulty: "", priority: "", status: "", revision_state: "", day: "", company_id: "", member_id: "", sort: "roadmap" };

export default function Bank({ track, title, language }: { track: string; title: string; language?: string }) {
  const [filters, setFilters] = useState(EMPTY);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [form, setForm] = useState<"question" | "topic" | null>(null);
  const topics = useApi<Topic[]>(`/topics?track=${track}`);
  const team = useApi<Team>("/team");
  const companies = useApi<{ id: number; name: string }[]>("/companies");
  const list = useApi<Page>(`/questions${query({ track, ...filters, page, page_size: PAGE_SIZE })}`);
  const open = useOpenQuestion();
  const coding = track === "dsa" || track === "sql";

  const set = (key: keyof typeof EMPTY) => (value: string) => {
    setFilters((f) => ({ ...f, [key]: value, ...(key === "topic_id" ? { subtopic: "" } : {}) }));
    setPage(1);
  };
  useEffect(() => {
    const id = setTimeout(() => search !== filters.search && set("search")(search), 300);
    return () => clearTimeout(id);
  }, [search]);
  // Open the language track on the student's preferred language.
  useEffect(() => {
    const preferred = topics.data?.find((t) => t.name === language);
    if (preferred) set("topic_id")(String(preferred.id));
  }, [language, topics.data?.length]);

  const data = list.data;
  const members = team.data?.members ?? [];
  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;
  const topic = topics.data?.find((t) => String(t.id) === filters.topic_id);

  return (
    <div className="space-y-4">
      <PageHeader title={title} subtitle={data && `${data.done} of ${data.total} shown items completed`}>
        <button className="btn" onClick={() => setForm("topic")}><Plus size={14} />Topic</button>
        <button className="btn" onClick={() => setForm("question")}><Plus size={14} />{coding ? "Question" : "Item"}</button>
        <a className="btn" href="/api/export/progress.csv"><Download size={14} />Progress CSV</a>
      </PageHeader>
      {data && <Bar value={data.total ? (100 * data.done) / data.total : 0} />}

      <div className="flex flex-wrap gap-2">
        <input className="input !w-56" placeholder="Search title, pattern or number" aria-label="Search" value={search} onChange={(e) => setSearch(e.target.value)} />
        <Select label="Topic" value={filters.topic_id} onChange={set("topic_id")} all="All topics" options={(topics.data ?? []).map((t) => [t.id, t.name])} />
        {topic && <Select label="Subtopic" value={filters.subtopic} onChange={set("subtopic")} all="All subtopics" options={topic.subtopics.map((s) => [s, s])} />}
        {coding && <Select label="Difficulty" value={filters.difficulty} onChange={set("difficulty")} all="Any difficulty" options={["Easy", "Medium", "Hard"]} />}
        <Select label="Priority" value={filters.priority} onChange={set("priority")} all="Any priority" options={[["Must Do", "Must Do"], ["Important", "Important"], ["Optional", "Optional"]]} />
        <Select label="Student" value={filters.member_id} onChange={set("member_id")} all="My status" options={members.map((m) => [m.id, `${m.name}'s status`])} />
        <Select label="Completion status" value={filters.status} onChange={set("status")} all="Any status" options={["not_started", "in_progress", "completed", "needs_practice"]} />
        <Select label="Revision status" value={filters.revision_state} onChange={set("revision_state")} all="Any revision" options={[["due", "Due"], ["scheduled", "Scheduled"], ["mastered", "Mastered"], ["none", "Not scheduled"]]} />
        <input className="input !w-24" type="number" min={1} max={365} placeholder="Day" aria-label="Plan day" value={filters.day} onChange={(e) => set("day")(e.target.value)} />
        {coding && <Select label="Company relevance" value={filters.company_id} onChange={set("company_id")} all="Any company" options={(companies.data ?? []).map((c) => [c.id, c.name])} />}
        <Select label="Sort" value={filters.sort} onChange={set("sort")} options={[["roadmap", "Roadmap order"], ["day", "Plan day"], ["difficulty", "Difficulty"], ["priority", "Priority"], ["number", "LeetCode number"], ["title", "Title"]]} />
        <button className="btn" onClick={() => { setFilters(EMPTY); setSearch(""); setPage(1); }}>Clear</button>
      </div>
      {filters.company_id && <p className="text-xs text-muted">Company relevance = questions your team tagged, plus Must Do questions from that company's general focus topics. It is not a record of past interview questions.</p>}

      {list.error && <ErrorBox message={list.error} retry={list.reload} />}
      {!data ? list.loading && <Loading /> : data.items.length === 0 ? <Card><Empty>No items match these filters.</Empty></Card> : (
        <div className="overflow-x-auto rounded-xl border border-line bg-panel">
          <table className="w-full text-sm">
            <thead className="border-b border-line text-left text-xs text-muted">
              <tr>
                <th className="p-2 pl-3">Done</th><th className="p-2">Title</th><th className="hidden p-2 md:table-cell">Subtopic</th>
                <th className="p-2">{coding ? "Level" : "Priority"}</th><th className="hidden p-2 lg:table-cell">Day</th><th className="p-2">My status</th>
                {members.length > 1 && <th className="hidden p-2 sm:table-cell">Team</th>}
              </tr>
            </thead>
            <tbody>
              {data.items.map((q) => (
                <ItemRow key={q.id} q={q} coding={coding} members={members} selected={filters.member_id} open={open} />
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && pages > 1 && (
        <div className="flex items-center justify-center gap-3 text-sm">
          <button className="btn" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={14} />Previous</button>
          <span>Page {page} of {pages}</span>
          <button className="btn" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next<ChevronRight size={14} /></button>
        </div>
      )}

      {form === "topic" && <FormModal title="New topic" onClose={() => setForm(null)} fields={[{ name: "name", label: "Topic name", required: true }]}
        onSubmit={(v) => api.post("/topics", { ...v, track })} />}
      {form === "question" && <FormModal title="Add your own" onClose={() => setForm(null)} initial={{ topic_id: filters.topic_id || undefined, subtopic: "Custom", priority: "Important", difficulty: "Medium" }}
        fields={[
          { name: "title", label: "Title", required: true },
          { name: "topic_id", label: "Topic", type: "select", options: (topics.data ?? []).map((t) => [t.id, t.name]) },
          { name: "subtopic", label: "Subtopic", required: true },
          { name: "difficulty", label: "Difficulty", type: "select", options: ["Easy", "Medium", "Hard"] },
          { name: "priority", label: "Priority", type: "select", options: [["Must Do", "Must Do"], ["Important", "Important"], ["Optional", "Optional"]] },
          { name: "url", label: "Link (optional)", type: "url" },
          { name: "pattern", label: "Pattern" },
          { name: "hint", label: "Hint or notes", type: "textarea" },
        ]}
        onSubmit={(v) => api.post("/questions", { ...v, topic_id: Number(v.topic_id) })} />}
    </div>
  );
}

function ItemRow({ q, coding, members, selected, open }: {
  q: Page["items"][number]; coding: boolean; members: Team["members"]; selected: string; open: (id: number) => void;
}) {
  const done = q.progress.completed_at !== null;
  // Status columns show the selected student; the checkbox always edits your own.
  const [mine, setMine] = useState(done);
  const theirStatus = selected ? q.members[selected] : q.progress.status;
  useEffect(() => setMine(done), [done]);
  return (
    <tr className="border-b border-line last:border-0 hover:bg-soft">
      <td className="p-2 pl-3">
        <input type="checkbox" className="size-4 accent-emerald-600" aria-label={`Mark ${q.title} complete`}
          disabled={!!selected} checked={selected ? theirStatus === "completed" || theirStatus === "needs_practice" : mine}
          onChange={async (e) => {
            setMine(e.target.checked);
            if (!await attempt(api.patch(`/questions/${q.id}/progress`, { status: e.target.checked ? "completed" : "not_started" }))) setMine(done);
          }} />
      </td>
      <td className="p-2">
        <div className="flex items-center gap-2">
          <button className="cursor-pointer text-left font-medium hover:text-accent" onClick={() => open(q.id)}>{q.title}</button>
          {q.url && <a href={q.url} target="_blank" rel="noopener noreferrer" aria-label={`Open ${q.title}`} className="text-muted hover:text-accent"><ExternalLink size={13} /></a>}
        </div>
        <div className="text-xs text-muted">{q.lc_number ? `LC ${q.lc_number} · ` : q.source === "GeeksforGeeks" ? "GFG · " : ""}{q.topic}{q.pattern && ` · ${q.pattern}`}</div>
      </td>
      <td className="hidden p-2 text-muted md:table-cell">{q.subtopic}</td>
      <td className="p-2"><Badge value={coding ? q.difficulty : q.priority} />{coding && <div className="mt-1 text-xs text-muted">{q.priority}</div>}</td>
      <td className="hidden p-2 tabular-nums lg:table-cell">{q.day ?? "—"}</td>
      <td className="p-2"><Badge value={theirStatus} />{q.revision_state === "due" && <div className="mt-1"><Badge value="due" /></div>}</td>
      {members.length > 1 && (
        <td className="hidden p-2 sm:table-cell">
          {members.length > 6 ? (
            <span className="text-xs text-muted">{members.filter((m) => ["completed", "needs_practice"].includes(q.members[m.id])).length}/{members.length} solved</span>
          ) : <div className="flex gap-1">
            {members.map((m) => {
              const solved = ["completed", "needs_practice"].includes(q.members[m.id]);
              return <span key={m.id} title={`${m.name}: ${solved ? "completed" : "pending"}`}
                className={`flex size-6 items-center justify-center rounded-full text-[10px] font-semibold ${solved ? "bg-emerald-600 text-white" : "bg-soft text-muted"}`}>
                {solved ? <Check size={12} /> : m.name[0]}
              </span>;
            })}
          </div>}
        </td>
      )}
    </tr>
  );
}
