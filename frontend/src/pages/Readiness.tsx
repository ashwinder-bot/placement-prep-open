import { Chart } from "../components/charts";
import { useOpenQuestion } from "../components/QuestionDrawer";
import { Bar, Card, Empty, ErrorBox, Loading, PageHeader, Ring, Select, Stat } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { query } from "../services/api";
import type { Team } from "../types";
import { useState } from "react";
import { Link } from "react-router-dom";

interface Data {
  overall: number; components: Record<string, number>; labels: Record<string, string>; weights: Record<string, number>;
  strongest: string | null; weakest: string | null; weekly_improvement: number;
  gaps: { key: string; label: string; score: number; weight: number; points_available: number }[];
  history: { date: string; overall: number }[];
  next_task: { question_id: number; title: string; reason: string } | null;
}

export default function Readiness() {
  const [member, setMember] = useState("");
  const team = useApi<Team>("/team");
  const { data, error, loading, reload } = useApi<Data>(`/readiness${query({ member_id: member })}`);
  const open = useOpenQuestion();
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  return (
    <div className="space-y-4">
      <PageHeader title="Placement Readiness" subtitle="An internal preparation metric. It is not a probability of getting placed.">
        <Select label="Student" value={member} onChange={setMember} all="Me" options={(team.data?.members ?? []).map((m) => [m.id, m.name])} />
      </PageHeader>
      <div className="grid gap-3 md:grid-cols-4">
        <div className="flex justify-center rounded-xl border border-line bg-panel p-3"><Ring value={data.overall} label="Current readiness" size={120} /></div>
        <Stat label="Weekly improvement" value={`${data.weekly_improvement >= 0 ? "+" : ""}${data.weekly_improvement}`} hint="points over 7 days" />
        <Stat label="Strongest topic" value={<span className="text-base">{data.strongest ?? "Not enough data"}</span>} />
        <Stat label="Weakest started topic" value={<span className="text-base">{data.weakest ?? "Not enough data"}</span>} />
      </div>
      {data.next_task && (
        <button className="w-full cursor-pointer rounded-xl border border-accent/40 bg-panel p-3 text-left text-sm" onClick={() => open(data.next_task!.question_id)}>
          <b>Recommended next: {data.next_task.title}</b> <span className="text-muted">· {data.next_task.reason}</span>
        </button>
      )}
      <Card title="Remaining gaps, largest first" action={<Link className="text-sm text-accent" to="/settings">Change weights</Link>}>
        {data.gaps.map((g) => (
          <div key={g.key} className="mb-2 grid grid-cols-[9rem_1fr] items-center gap-2 text-sm sm:grid-cols-[11rem_1fr_14rem]">
            <span>{g.label}</span><Bar value={g.score} />
            <span className="col-start-2 text-xs text-muted sm:col-start-3">{g.score}% · weight {g.weight} · {g.points_available} points to gain</span>
          </div>
        ))}
      </Card>
      <Card title="Readiness history">{data.history.length > 1 ? <Chart line dates x="date" data={data.history} series={[{ key: "overall", name: "Readiness" }]} /> : <Empty>A point is recorded each day you open the app.</Empty>}</Card>
      <Card title="How it is calculated">
        <ul className="list-disc space-y-1 pl-5 text-sm">
          <li>Each item's mastery = 35% for completing it + up to 25% for confidence + up to 40% for three successful revisions.</li>
          <li>That is reduced if it was solved with a hint (×0.85), after seeing the solution (×0.65) or still needs practice (×0.5). Unrated is ×0.9.</li>
          <li>Component scores weight Must Do items 3, Important 2 and Optional 0.5.</li>
          <li>OA and mock components average your last five results, and count fully only after three.</li>
          <li>The overall score is the weighted average of the components.</li>
        </ul>
      </Card>
    </div>
  );
}
