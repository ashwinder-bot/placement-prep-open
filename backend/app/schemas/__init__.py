import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator

Outcome = Literal["independent", "hint", "solution", "need_practice", "mastered"]
Status = Literal["not_started", "in_progress", "completed", "needs_practice"]
Difficulty = Literal["Easy", "Medium", "Hard"]
Priority = Literal["Must Do", "Important", "Optional"]
Track = Literal["dsa", "sql", "cs", "sysdesign", "aiml", "lang"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Register(Input):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    invite_code: str = ""
    signup_code: str = ""


class Login(Input):
    email: EmailStr
    password: str = Field(max_length=128)
    otp: str = Field("", max_length=10)


class PasswordReset(Input):
    email: EmailStr
    recovery_code: str = Field(max_length=64)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordConfirm(Input):
    password: str = Field(max_length=128)


class OtpCode(Input):
    code: str = Field(max_length=10)


class ProfileUpdate(Input):
    name: str | None = Field(None, min_length=1, max_length=80)
    preferred_language: Literal["C++", "Python", "Java", "JavaScript"] | None = None
    current_password: str | None = None
    new_password: str | None = Field(None, min_length=8, max_length=128)


class TeamUpdate(Input):
    name: str | None = Field(None, min_length=1, max_length=80)
    weekly_question_target: int | None = Field(None, ge=1, le=200)
    weekly_hours_target: int | None = Field(None, ge=1, le=100)
    weights: dict[str, float] | None = None
    revision_intervals: list[int] | None = Field(None, min_length=1, max_length=10)

    @field_validator("revision_intervals")
    @classmethod
    def _intervals(cls, value):
        if value and (any(v < 1 or v > 180 for v in value) or len(set(value)) != len(value)):
            raise ValueError("intervals must be different whole days between 1 and 180")
        return sorted(value) if value else value


class PlanUpdate(Input):
    start_date: dt.date
    duration_days: Literal[60, 75, 90]
    target_date: dt.date | None = None


class TaskCreate(Input):
    date: dt.date
    title: str = Field(min_length=1, max_length=400)
    category: Literal["custom", "dsa", "core", "interview", "revision", "advanced", "sql", "assessment"] = "custom"
    question_id: int | None = None


class TaskUpdate(Input):
    date: dt.date | None = None
    title: str | None = Field(None, min_length=1, max_length=400)
    completed: bool | None = None
    notes: str | None = Field(None, max_length=10000)
    confidence: int | None = Field(None, ge=0, le=5)
    difficulty_experienced: int | None = Field(None, ge=1, le=5)
    marked_revision: bool | None = None
    time_spent: int | None = Field(None, ge=0, le=1440)


class ProgressUpdate(Input):
    status: Status | None = None
    outcome: Outcome | None = None
    confidence: int | None = Field(None, ge=0, le=5)
    difficulty_experienced: int | None = Field(None, ge=1, le=5)
    notes: str | None = Field(None, max_length=10000)
    marked_revision: bool | None = None
    time_spent: int | None = Field(None, ge=0, le=6000)


class AttemptIn(Input):
    outcome: Outcome
    confidence: int = Field(ge=0, le=5)


class QuestionIn(Input):
    title: str = Field(min_length=1, max_length=255)
    topic_id: int
    subtopic: str = Field("Custom", min_length=1, max_length=120)
    difficulty: Difficulty = "Medium"
    priority: Priority = "Important"
    url: HttpUrl | Literal[""] = ""
    hint: str = Field("", max_length=2000)
    pattern: str = Field("", max_length=120)


class TopicIn(Input):
    name: str = Field(min_length=1, max_length=120)
    track: Track


class SessionIn(Input):
    minutes: int = Field(ge=1, le=720)
    label: str = Field("", max_length=200)
    date: dt.date | None = None
    shared: bool = False


class TimerStart(Input):
    question_id: int | None = None
    task_id: int | None = None
    label: str = Field("", max_length=200)
    shared: bool = False


class MistakeIn(Input):
    question_id: int | None = None
    mistake_type: Literal["edge_case", "off_by_one", "wrong_pattern", "complexity", "implementation",
                          "misread", "concept_gap", "other"] = "other"
    attempted: str = Field("", max_length=5000)
    stuck_at: str = Field("", max_length=5000)
    mistake: str = Field(min_length=1, max_length=5000)
    correct_approach: str = Field("", max_length=5000)
    pattern: str = Field("", max_length=120)
    complexity: str = Field("", max_length=120)
    personal_notes: str = Field("", max_length=5000)
    confidence: int = Field(0, ge=0, le=5)
    revisit_date: dt.date | None = None


class NoteIn(Input):
    question_id: int | None = None
    kind: Literal["note", "explanation"] = "note"
    title: str = Field(min_length=1, max_length=200)
    body: str = Field("", max_length=20000)
    shared: bool = False


Score = Field(ge=1, le=10)


class MockIn(Input):
    interviewer_id: int
    candidate_id: int
    date: dt.date
    area: Literal["DSA", "OOP", "OS", "DBMS", "CN", "SQL", "System Design", "AI/ML", "HR"]
    questions_asked: str = Field(min_length=1, max_length=5000)
    correctness: int = Score
    communication: int = Score
    problem_solving: int = Score
    time_complexity: int = Score
    code_quality: int = Score
    confidence: int = Score
    feedback: str = Field("", max_length=5000)
    improvements: str = Field("", max_length=5000)


class QuizStart(Input):
    category: str
    count: int = Field(10, ge=3, le=50)
    minutes: int = Field(10, ge=1, le=120)


class QuizSubmit(Input):
    answers: dict[int, int]


class AssessmentIn(Input):
    date: dt.date
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=60)
    score: float = Field(ge=0)
    max_score: float = Field(gt=0)
    accuracy: float = Field(ge=0, le=100)
    minutes_taken: int = Field(0, ge=0, le=600)
    weak_areas: str = Field("", max_length=2000)
    mistakes: str = Field("", max_length=5000)


class CompanyIn(Input):
    name: str = Field(min_length=1, max_length=120)
    category: Literal["product", "fintech", "finance", "services", "consulting"] = "product"
    careers_url: HttpUrl | Literal[""] = ""


class ApplicationIn(Input):
    status: Literal["not_applied", "planning", "applied", "assessment", "interview", "offer", "rejected"]
    assessment_date: dt.date | None = None
    interview_date: dt.date | None = None
    notes: str = Field("", max_length=10000)
    verified_info: str = Field("", max_length=10000)
    verified_source: HttpUrl | Literal[""] = ""


class EventIn(Input):
    kind: Literal["study", "assessment", "interview", "deadline", "custom", "revision"]
    title: str = Field(min_length=1, max_length=200)
    date: dt.date
    time: str = Field("", pattern=r"^$|^([01]\d|2[0-3]):[0-5]\d$")
    company_id: int | None = None
    notes: str = Field("", max_length=5000)
    shared: bool = False
    done: bool = False
