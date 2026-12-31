import { ChevronDown, ExternalLink, Play, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Task } from "../types";
import { duration } from "../utils/format";
import { useOpenQuestion } from "./QuestionDrawer";
import { attempt, Badge, Select, Stars } from "./ui";

export function TaskItem({ task, compact }: { task: Task; compact?: boolean }) {
  const [open, setOpen] = useState(false);
  const [draft, setDraft] = useState({ title: task.title, date: task.date, time: String(task.time_spent), notes: task.notes });
  const openQuestion = useOpenQuestion();
  // Tick immediately; fall back to the saved value if the request fails.
  const [done, setDone] = useState(task.completed);
  useEffect(() => setDone(task.completed), [task.completed]);
  useEffect(() => setDraft({ title: task.title, date: task.date, time: String(task.time_spent), notes: task.notes }),
    [task.title, task.date, task.time_spent, task.notes]);
  const patch = (body: object) => attempt(api.patch(`/tasks/${task.id}`, body));

  return (
    <li className="border-b border-line py-2 last:border-0">
      <div className="flex items-center gap-2.5">
        <input type="checkbox" className="size-4 shrink-0 accent-emerald-600" checked={done}
          aria-label={`Done: ${task.title}`} onChange={async (e) => {
            setDone(e.target.checked);
            if (!await patch({ completed: e.target.checked })) setDone(task.completed);
          }} />
        <button className={`min-w-0 flex-1 cursor-pointer text-left text-sm ${done ? "text-muted line-through" : ""}`}
          onClick={() => (task.question_id ? openQuestion(task.question_id) : setOpen(!open))}>
          {task.title}
        </button>
        {task.question && !compact && <Badge value={task.question.difficulty} />}
        {task.time_spent > 0 && <span className="text-xs text-muted">{duration(task.time_spent)}</span>}
        {task.question?.url && <a href={task.question.url} target="_blank" rel="noopener noreferrer" className="text-muted hover:text-accent" aria-label={`Open ${task.title}`}><ExternalLink size={15} /></a>}
        {!compact && <button className="cursor-pointer text-muted" aria-expanded={open} aria-label="Task details" onClick={() => setOpen(!open)}><ChevronDown size={16} className={open ? "rotate-180" : ""} /></button>}
      </div>
      {open && (
        <div className="fade-in mt-2 grid gap-2 rounded-lg bg-soft p-3 text-sm sm:grid-cols-2">
          <label>Title<input className="input" value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} /></label>
          <label>Scheduled date<input className="input" type="date" value={draft.date} onChange={(e) => setDraft({ ...draft, date: e.target.value })} /></label>
          <label>Time spent (min)<input className="input" type="number" min={0} max={1440} value={draft.time} onChange={(e) => setDraft({ ...draft, time: e.target.value })} /></label>
          <div>Difficulty felt
            <div><Select label="Difficulty experienced" value={String(task.difficulty_experienced ?? "")} all="Not rated" options={["1", "2", "3", "4", "5"]}
              onChange={(v) => patch({ difficulty_experienced: v ? Number(v) : null })} /></div>
          </div>
          <div>Confidence<Stars label="Confidence" value={task.confidence} onChange={(confidence) => patch({ confidence })} /></div>
          <label className="flex items-center gap-2"><input type="checkbox" checked={task.marked_revision} onChange={(e) => patch({ marked_revision: e.target.checked })} />Mark for revision</label>
          <label className="sm:col-span-2">Notes<textarea className="input" value={draft.notes} onChange={(e) => setDraft({ ...draft, notes: e.target.value })} /></label>
          <div className="flex flex-wrap gap-2 sm:col-span-2">
            <button className="btn btn-primary" onClick={() => patch({
              ...(draft.title !== task.title ? { title: draft.title } : {}),
              ...(draft.date !== task.date ? { date: draft.date } : {}),
              ...(draft.time !== String(task.time_spent) ? { time_spent: Number(draft.time) } : {}),
              notes: draft.notes,
            })}>Save</button>
            <button className="btn" onClick={() => attempt(api.post("/sessions/start", { task_id: task.id }))}><Play size={14} />Start timer</button>
            <button className="btn btn-danger" onClick={() => confirm("Delete this task?") && attempt(api.del(`/tasks/${task.id}`))}><Trash2 size={14} />Delete</button>
          </div>
        </div>
      )}
    </li>
  );
}
