import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { niceDate } from "../utils/format";

export const SERIES = ["var(--s1)", "var(--s2)", "var(--s3)"];
const axis = { fontSize: 11, fill: "var(--muted)" };
const tooltip = { background: "var(--panel)", border: "1px solid var(--line)", borderRadius: 8, fontSize: 12, color: "var(--ink)" };

export function Chart({ data, x, series, line, dates, height = 220, vertical }: {
  data: object[]; x: string; series: { key: string; name: string }[]; line?: boolean; dates?: boolean; height?: number; vertical?: boolean;
}) {
  const Root = line ? LineChart : BarChart;
  const format = (v: string) => (dates ? niceDate(v) : v);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <Root data={data} layout={vertical ? "vertical" : "horizontal"} margin={{ top: 4, right: 8, left: vertical ? 8 : -20, bottom: 0 }}>
        <CartesianGrid stroke="var(--grid)" vertical={!!vertical} horizontal={!vertical} />
        {vertical ? <>
          <XAxis type="number" tick={axis} domain={[0, 100]} />
          <YAxis type="category" dataKey={x} tick={axis} width={140} interval={0} />
        </> : <>
          <XAxis dataKey={x} tick={axis} tickFormatter={format} />
          <YAxis tick={axis} allowDecimals={false} />
        </>}
        <Tooltip contentStyle={tooltip} labelFormatter={(v) => format(String(v))} cursor={{ fill: "var(--soft)" }} />
        {series.length > 1 && <Legend wrapperStyle={{ fontSize: 12 }} />}
        {series.map((s, i) => line
          ? <Line key={s.key} dataKey={s.key} name={s.name} stroke={SERIES[i]} strokeWidth={2} dot={{ r: 3 }} isAnimationActive={false} />
          : <Bar key={s.key} dataKey={s.key} name={s.name} fill={SERIES[i]} radius={vertical ? [0, 4, 4, 0] : [4, 4, 0, 0]} isAnimationActive={false} />)}
      </Root>
    </ResponsiveContainer>
  );
}

export function Heatmap({ data }: { data: { date: string; count: number }[] }) {
  const offset = (new Date(`${data[0].date}T00:00:00`).getDay() + 6) % 7;
  const shade = (n: number) => (n === 0 ? "var(--soft)" : `color-mix(in srgb, var(--accent) ${Math.min(30 + n * 14, 100)}%, var(--panel))`);
  return (
    <div className="overflow-x-auto">
      <div className="grid w-max grid-flow-col grid-rows-7 gap-1">
        {Array.from({ length: offset }, (_, i) => <span key={i} />)}
        {data.map((d) => <span key={d.date} className="size-3 rounded-[3px]" style={{ background: shade(d.count) }} title={`${niceDate(d.date, true)}: ${d.count} activities`} />)}
      </div>
    </div>
  );
}
