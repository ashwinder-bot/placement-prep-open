import { useState } from "react";
import { useOpenQuestion } from "../components/QuestionDrawer";
import { attempt, Badge, Card, Empty, ErrorBox, Loading, PageHeader, Stars } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import type { Progress, Question } from "../types";
import { niceDate, titleCase } from "../utils/format";

interface Item { question: Question; due_date: string; interval_days: number; progress: Progress }
interface Data { due: Item[]; upcoming: Item[]; history: { id: number; title: string; outcome: string; confidence: number; created_at: string; question_id: number }[] }

function Due({ item }: { item: Item }) {
  const open = useOpenQuestion();
  const [confidence, setConfidence] = useState(item.progress.confidence || 3);
  return (
    <div className="border-b border-line py-3 last:border-0">
      <div className="flex flex-wrap items-center gap-2">
        <button className="cursor-pointer text-sm font-medium hover:text-accent" onClick={() => open(item.question.id)}>{item.question.title}</button>
        <Badge value={item.question.difficulty} />
        {item.progress.status === "needs_practice" && <Badge value="needs_practice" />}
        <span className="text-xs text-muted">{item.question.topic} · due {niceDate(item.due_date)}</span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        <Stars label="Confidence" value={confidence} onChange={setConfidence} />
        {([["independent", "Solved independently"], ["hint", "With hint"], ["solution", "After solution"], ["need_practice", "Need practice"], ["mastered", "Mastered"]]).map(([outcome, label]) => (
          <button key={outcome} className="btn !py-1 !text-xs" onClick={() => attempt(api.post(`/revisions/${item.question.id}/attempt`, { outcome, confidence }))}>{label}</button>
        ))}
      </div>
    </div>
  );
}

export default function Revision() {
  const { data, error, loading, reload } = useApi<Data>("/revisions");
  const open = useOpenQuestion();
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  return (
    <div className="space-y-4">
      <PageHeader title="Revision Tracker" subtitle="Spaced repetition. Items you struggled with come back sooner and appear first." />
      <Card title={`Due today (${data.due.length})`}>
        {data.due.length ? data.due.map((i) => <Due key={i.question.id} item={i} />) : <Empty>Nothing due. Completed questions are scheduled automatically.</Empty>}
      </Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Upcoming">
          {data.upcoming.length ? data.upcoming.map((i) => (
            <button key={i.question.id} onClick={() => open(i.question.id)} className="flex w-full cursor-pointer justify-between gap-2 py-1 text-left text-sm">
              <span className="truncate">{i.question.title}</span><span className="shrink-0 text-muted">{niceDate(i.due_date)}</span>
            </button>
          )) : <Empty>No upcoming revisions.</Empty>}
        </Card>
        <Card title="My revision history">
          {data.history.length ? data.history.map((h) => (
            <button key={h.id} onClick={() => open(h.question_id)} className="block w-full cursor-pointer py-1 text-left text-sm">
              {h.title} <span className="text-muted">· {titleCase(h.outcome)} · {h.confidence}/5 · {niceDate(h.created_at)}</span>
            </button>
          )) : <Empty>No attempts recorded.</Empty>}
        </Card>
      </div>
    </div>
  );
}
