export type Status = "not_started" | "in_progress" | "completed" | "needs_practice";
export type Outcome = "independent" | "hint" | "solution" | "need_practice" | "mastered";

export interface User { id: number; name: string; email: string; preferred_language: string; team_id: number; two_factor: boolean; has_recovery_code: boolean }

export interface Progress {
  status: Status; outcome: Outcome | null; confidence: number; difficulty_experienced: number | null;
  notes: string; marked_revision: boolean; mastered: boolean; completed_at: string | null;
}

export interface Question {
  id: number; code: string; kind: "coding" | "sql" | "concept" | "design"; track: string; title: string;
  topic_id: number; topic: string; subtopic: string; pattern: string; difficulty: string; priority: string;
  lc_number: number | null; url: string; source: string; premium: boolean; est_minutes: number;
  time_complexity: string; space_complexity: string; hint: string; recommended_day: number | null; custom: boolean;
  details?: Details;
}

export interface Details {
  explanation?: string; interview?: { q: string; a: string }[]; functional?: string[]; non_functional?: string[];
  architecture?: string; database?: string; api?: string[]; scaling?: string; tradeoffs?: string; followups?: string[];
}

export interface ListedQuestion extends Question {
  progress: Progress; revision_state: string; day: number | null; members: Record<string, Status>;
}

export interface Page { items: ListedQuestion[]; total: number; done: number; page: number; page_size: number }

export interface Task {
  id: number; date: string; category: string; title: string; question_id: number | null; is_custom: boolean;
  completed: boolean; time_spent: number; notes: string; confidence: number; difficulty_experienced: number | null;
  marked_revision: boolean; question: Question | null;
}

export interface Plan {
  start_date: string; duration_days: number; target_date: string; current_day: number; started: boolean;
  days_until_start: number; days_remaining: number;
}

export interface Member {
  id: number; name: string; completion: Record<string, number>; readiness: number; streak: number;
  total_minutes: number; consistency: number;
  week: { minutes: number; solved: number; revised: number; active_days: number };
  solved: { total: number; today: number; easy: number; medium: number; hard: number; sql: number; available: number };
}

export interface Team {
  id: number; name: string; invite_code: string; weekly_question_target: number; weekly_hours_target: number;
  weights: Record<string, number>; weight_labels: Record<string, string>; revision_intervals: number[];
  members: { id: number; name: string; preferred_language: string }[];
}

export interface Topic { id: number; name: string; track: string; subtopics: string[]; custom: boolean }
