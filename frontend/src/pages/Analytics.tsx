import { useState } from "react";
import { Chart } from "../components/charts";
import { Card, Empty, ErrorBox, Loading, PageHeader, Select, Stat } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { query } from "../services/api";
import type { Member, Team } from "../types";

interface Data {
  daily: { date: string; minutes: number; solved: number; revised: number }[];
  weekly: { week: string; hours: number; solved: number; revised: number }[];
  topics: { topic_id: number; topic: string; track: string; total: number; done: number; completion: number; mastery: number; confidence: number; needs_practice: number }[];
  solved: Member["solved"];
  assessments: { date: string; percent: number }[];
  mocks: { date: string; overall: number }[];
}

export default function Analytics() {
  const [days, setDays] = useState("30");
  const [member, setMember] = useState("");
  const team = useApi<Team>("/team");
  const { data, error, loading, reload } = useApi<Data>(`/analytics${query({ days, member_id: member })}`);
  if (!data) return loading ? <Loading /> : <ErrorBox message={error} retry={reload} />;
  return (
    <div className="space-y-4">
      <PageHeader title="Progress Analytics" subtitle="Every chart is drawn from recorded activity.">
        <Select label="Student" value={member} onChange={setMember} all="Me" options={(team.data?.members ?? []).map((m) => [m.id, m.name])} />
        <Select label="Range" value={days} onChange={setDays} options={[["14", "14 days"], ["30", "30 days"], ["90", "90 days"]]} />
      </PageHeader>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="DSA solved" value={data.solved.total} hint={`of ${data.solved.available}`} />
        <Stat label="Easy / Medium / Hard" value={`${data.solved.easy}/${data.solved.medium}/${data.solved.hard}`} />
        <Stat label="SQL solved" value={data.solved.sql} />
        <Stat label="Solved today" value={data.solved.today} />
      </div>
      <Card title="Study minutes per day"><Chart data={data.daily} x="date" dates series={[{ key: "minutes", name: "Minutes" }]} /></Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Weekly hours, last 12 weeks"><Chart data={data.weekly} x="week" dates series={[{ key: "hours", name: "Hours" }]} /></Card>
        <Card title="Weekly problems and revisions"><Chart line data={data.weekly} x="week" dates series={[{ key: "solved", name: "Solved" }, { key: "revised", name: "Revised" }]} /></Card>
        <Card title="Assessment scores (%)">{data.assessments.length ? <Chart line data={data.assessments} x="date" dates series={[{ key: "percent", name: "Score %" }]} /> : <Empty>No assessments yet.</Empty>}</Card>
        <Card title="Mock interview scores (out of 10)">{data.mocks.length ? <Chart line data={data.mocks} x="date" dates series={[{ key: "overall", name: "Overall" }]} /> : <Empty>No mock interviews yet.</Empty>}</Card>
      </div>
      <Card title="Topic by topic">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted"><tr><th className="py-1">Topic</th><th>Done</th><th>Completion</th><th>Mastery</th><th>Confidence</th><th>Needs practice</th></tr></thead>
            <tbody>{data.topics.map((t) => (
              <tr key={t.topic_id} className="border-t border-line tabular-nums"><td className="py-1.5 pr-2">{t.topic}</td><td>{t.done}/{t.total}</td><td>{t.completion}%</td><td>{t.mastery}%</td><td>{t.confidence || "—"}</td><td>{t.needs_practice || "—"}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
