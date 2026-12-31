import { Pencil, Plus, Timer, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Chart } from "../components/charts";
import { attempt, Badge, Card, Empty, ErrorBox, FormModal, Loading, PageHeader, Select, type Field } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { isoDate, niceDate } from "../utils/format";

interface Result { id: number; date: string; title: string; category: string; score: number; max_score: number; accuracy: number; minutes_taken: number; weak_areas: string; mistakes: string; source: string }
interface Quiz { attempt_id: number; minutes: number; questions: { id: number; category: string; prompt: string; options: string[] }[] }
interface Review { score: number; max_score: number; accuracy: number; late: boolean; review: { id: number; prompt: string; options: string[]; chosen: number | null; answer: number; explanation: string; correct: boolean }[] }

const FIELDS: Field[] = [
  { name: "title", label: "Test name", required: true }, { name: "category", label: "Category", required: true },
  { name: "date", label: "Date", type: "date", required: true },
  { name: "score", label: "Score", type: "number", min: 0, step: "any", required: true },
  { name: "max_score", label: "Maximum score", type: "number", min: 1, step: "any", required: true },
  { name: "accuracy", label: "Accuracy %", type: "number", min: 0, max: 100, step: "any", required: true },
  { name: "minutes_taken", label: "Time taken (min)", type: "number", min: 0 },
  { name: "weak_areas", label: "Weak areas", type: "textarea" }, { name: "mistakes", label: "Mistakes", type: "textarea" },
];

function Runner({ quiz, onDone }: { quiz: Quiz; onDone: () => void }) {
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [left, setLeft] = useState(quiz.minutes * 60);
  const [result, setResult] = useState<Review>();
  const [error, setError] = useState("");
  const latest = useRef(answers);
  latest.current = answers;
  const sent = useRef(false);

  async function submit() {
    if (sent.current) return;
    sent.current = true;
    try {
      setResult(await api.post<Review>(`/quizzes/${quiz.attempt_id}/submit`, { answers: latest.current }));
    } catch (e) {
      sent.current = false;
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    const end = Date.now() + quiz.minutes * 60_000;
    const id = setInterval(() => {
      const seconds = Math.max(0, Math.round((end - Date.now()) / 1000));
      setLeft(seconds);
      if (seconds === 0) { clearInterval(id); void submit(); }
    }, 500);
    return () => clearInterval(id);
  }, []);

  if (result) return (
    <Card title={`Score ${result.score}/${result.max_score} · accuracy ${result.accuracy}%${result.late ? " · submitted late" : ""}`} action={<button className="btn btn-primary" onClick={onDone}>Done</button>}>
      {result.review.map((r, i) => (
        <div key={r.id} className="border-b border-line py-2 text-sm last:border-0">
          <div className="font-medium">{i + 1}. {r.prompt} <Badge tone={r.correct ? "green" : "red"} label={r.correct ? "Correct" : "Wrong"} /></div>
          {!r.correct && <div className="text-muted">Your answer: {r.chosen === null ? "none" : r.options[r.chosen]} · Correct: {r.options[r.answer]}</div>}
          <div className="text-muted">{r.explanation}</div>
        </div>
      ))}
    </Card>
  );
  return (
    <Card title={<span className="flex items-center gap-2"><Timer size={16} />{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")} remaining</span>}
      action={<button className="btn btn-primary" onClick={submit}>Submit test</button>}>
      {error && <ErrorBox message={error} retry={submit} />}
      {quiz.questions.map((q, i) => (
        <fieldset key={q.id} className="border-b border-line py-3 text-sm last:border-0">
          <legend className="font-medium">{i + 1}. {q.prompt}</legend>
          <div className="mt-2 grid gap-1 sm:grid-cols-2">
            {q.options.map((option, n) => (
              <label key={n} className={`flex cursor-pointer items-center gap-2 rounded-lg border p-2 ${answers[q.id] === n ? "border-accent" : "border-line"}`}>
                <input type="radio" name={`q${q.id}`} checked={answers[q.id] === n} onChange={() => setAnswers({ ...answers, [q.id]: n })} />{option}
              </label>
            ))}
          </div>
        </fieldset>
      ))}
    </Card>
  );
}

export default function Assessments() {
  const categories = useApi<{ category: string; questions: number }[]>("/quizzes");
  const results = useApi<Result[]>("/assessments");
  const [setup, setSetup] = useState({ category: "Mixed", count: "10", minutes: "10" });
  const [quiz, setQuiz] = useState<Quiz>();
  const [form, setForm] = useState<Partial<Result> | null>(null);
  const rows = results.data ?? [];

  return (
    <div className="space-y-4">
      <PageHeader title="Online Assessment Preparation" subtitle="Timed practice tests are scored on the server. Log external tests to track improvement.">
        <button className="btn" onClick={() => setForm({ date: isoDate() })}><Plus size={14} />Log external test</button>
      </PageHeader>
      {quiz ? <Runner key={quiz.attempt_id} quiz={quiz} onDone={() => setQuiz(undefined)} /> : (
        <Card title="Start a timed practice test">
          <div className="flex flex-wrap items-end gap-2 text-sm">
            <label>Category<div><Select label="Category" value={setup.category} onChange={(category) => setSetup({ ...setup, category })} options={[["Mixed", "Mixed"], ...(categories.data ?? []).map((c): [string, string] => [c.category, `${c.category} (${c.questions})`])]} /></div></label>
            <label>Questions<div><Select label="Question count" value={setup.count} onChange={(count) => setSetup({ ...setup, count })} options={["5", "10", "20", "30"]} /></div></label>
            <label>Minutes<div><Select label="Minutes" value={setup.minutes} onChange={(minutes) => setSetup({ ...setup, minutes })} options={["5", "10", "20", "30", "45"]} /></div></label>
            <button className="btn btn-primary" onClick={() => attempt(api.post<Quiz>("/quizzes/start", { category: setup.category, count: Number(setup.count), minutes: Number(setup.minutes) }).then(setQuiz))}>Start test</button>
          </div>
          <p className="mt-2 text-xs text-muted">For coding rounds, solve problems from the DSA bank with the timer running.</p>
        </Card>
      )}
      {rows.length > 1 && <Card title="Score over time (%)"><Chart line dates x="date" series={[{ key: "percent", name: "Score %" }]} data={[...rows].reverse().map((r) => ({ date: r.date, percent: Math.round((100 * r.score) / r.max_score) }))} /></Card>}
      <Card title="Test history">
        {results.error && <ErrorBox message={results.error} retry={results.reload} />}
        {results.loading ? <Loading /> : rows.length === 0 ? <Empty>No tests yet.</Empty> : rows.map((r) => (
          <div key={r.id} className="flex flex-wrap items-start justify-between gap-2 border-b border-line py-2 text-sm last:border-0">
            <div className="min-w-0">
              <div className="font-medium">{r.title} <Badge tone={r.source === "practice" ? "blue" : "gray"} label={r.source} /></div>
              <div className="text-muted">{niceDate(r.date, true)} · {r.category} · {r.score}/{r.max_score} · accuracy {r.accuracy}% · {r.minutes_taken} min</div>
              {r.weak_areas && <div className="text-muted">Weak: {r.weak_areas}</div>}
              {r.mistakes && <details className="text-muted"><summary className="cursor-pointer">Mistakes</summary><p className="whitespace-pre-wrap">{r.mistakes}</p></details>}
            </div>
            <div className="flex gap-1">
              {r.source !== "practice" && <button className="btn !p-1.5" aria-label="Edit" onClick={() => setForm(r)}><Pencil size={14} /></button>}
              <button className="btn btn-danger !p-1.5" aria-label="Delete" onClick={() => confirm("Delete this result?") && attempt(api.del(`/assessments/${r.id}`))}><Trash2 size={14} /></button>
            </div>
          </div>
        ))}
      </Card>
      {form && <FormModal title={form.id ? "Edit test" : "Log a test"} fields={FIELDS} initial={form} onClose={() => setForm(null)}
        onSubmit={(v) => (form.id ? api.put(`/assessments/${form.id}`, v) : api.post("/assessments", v))} />}
    </div>
  );
}
