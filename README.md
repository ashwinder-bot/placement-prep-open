# Placement Prep

A self-hosted study tracker for campus placement preparation, for one student or a group (up to 50 by default) who compete on a leaderboard: a
60/75/90-day roadmap that starts with Trees, then Dynamic Programming, then Graphs; a question bank; spaced
revision; mock interviews; analytics; and a side-by-side team view. React + FastAPI + SQLite/PostgreSQL.

This project is not affiliated with or endorsed by LeetCode, GeeksforGeeks or any company listed in it.

## What is inside

| Area | Content |
| --- | --- |
| DSA | 390 problems in your 13-phase order, with priority, pattern, complexity and hint |
| SQL | 53 LeetCode SQL problems |
| Theory | 84 CS and HR items, 53 system design (including 22 design exercises), 63 AI/ML, 36 language items |
| Online assessment | 60 multiple-choice questions, timed and scored on the server |
| Companies | 26 profiles (general advice only) plus your own |

LeetCode numbers, titles, difficulty and URLs come from a public index of LeetCode problems
([Zanger67/leetcode-question-data](https://github.com/Zanger67/leetcode-question-data)), not from memory.
Topics LeetCode does not cover link to GeeksforGeeks. `Meeting Rooms` and `Meeting Rooms II` need LeetCode Premium.

Company profiles are **general preparation recommendations**, not verified hiring patterns. Record facts you
confirm yourself (with a source link) in each company's "Verified by us" section.

## Groups and accounts

One site can host several groups. Each student has a separate account and progress.

A site can require a signup code (`SIGNUP_CODE`) or be open to anyone (`OPEN_SIGNUP=true`).

1. The first student chooses **Create an account** and enters the signup code if the site asks for one, leaving the invite code empty.
   This starts a new group.
2. They open **Settings & Team** and copy the invite code.
3. Everyone else creates an account with that invite code (and the signup code, if any).

Group members can see each other's progress, readiness, analytics and mock interview feedback, so only invite
people who are happy with that. Any member can change the group's targets and scoring weights.

### Leaderboard

Points are ranked for the last 7 days and all time:

* solved questions, scaled by difficulty and by mastery (confidence and successful revisions);
* 3 points for a successful revision, once per question per day;
* one point per correct answer in the best practice test per category per day, at most 10.

Outside assessment scores and mock interviews are typed in by students, so they earn no points. Solving a problem
is also self-reported: the app cannot check it, so this is a friendly competition, not a proctored one.

Or create the first two from a terminal (you will be asked for passwords; add `--generate` for random ones):

```bash
cd backend
python -m app.seed.users student1@example.com student2@example.com          # local
docker compose exec app python -m app.seed.users student1@example.com student2@example.com   # Docker
```

Use real addresses you like; no email is ever sent. There is no password-reset email; see [Passwords and account safety](#passwords-and-account-safety).

## Run with Docker (PostgreSQL)

```bash
cp .env.example .env      # set POSTGRES_PASSWORD, SECRET_KEY, SIGNUP_CODE
docker compose up -d --build
docker compose logs -f app
```

Open http://localhost:8000. Other devices on the same Wi-Fi can use `http://<this-computer's-IP>:8000`.
This is plain http, so only use it on a network you trust.

```bash
docker compose down                       # stop, keep data
docker compose exec db pg_dump -U placement placement > backup.sql   # back up
```

`docker compose down -v` deletes the database.

## Local development

Needs Python 3.12+ and Node 22+. SQLite is used when `DATABASE_URL` is not set.

### Linux / macOS

```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head && python -m app.seed.loader
uvicorn app.main:app --reload
# second terminal
cd frontend && npm ci && npm run dev
```

### Windows PowerShell

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed.loader
uvicorn app.main:app --reload
# second window
cd frontend
npm ci
npm run dev
```

If activation is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

### Windows CMD

```bat
cd backend
py -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed.loader
uvicorn app.main:app --reload
REM second window
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. API docs (development only): http://127.0.0.1:8000/api/docs.

Docker commands above are the same in PowerShell and CMD (use `copy .env.example .env`).

## Environment variables

See `.env.example`.

| Variable | Purpose |
| --- | --- |
| `ENVIRONMENT` | `production` enforces a strong secret, a signup code and Secure cookies |
| `DATABASE_URL` | SQLite or PostgreSQL URL |
| `SECRET_KEY` | Signs sessions. `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SIGNUP_CODE` | If set, needed to create an account |
| `OPEN_SIGNUP` | `true` lets anyone register in production without a code. Bots can too |
| `COOKIE_SECURE` | `false` only for plain http, such as local Docker |
| `FORWARDED_ALLOW_IPS` | Docker image: proxy addresses trusted to report the client IP (default: local only) |
| `GROUP_SIZE` | Most students in one group (default 50) |
| `APP_TIMEZONE` | Decides what "today" means (default `Asia/Kolkata`) |
| `DEFAULT_START_DATE` | Plan start for new accounts (default: the day the account is created) |

## Passwords and account safety

* At signup each student gets a **recovery code**, shown once. **Forgot password** on the sign-in screen uses it
  to set a new password, so no email service is needed. Accounts made earlier can create one in Settings.
* **Two-step sign-in** with an authenticator app has its own Authenticator page and is offered right after signup.
* If someone loses both, an administrator with database access runs
  `python -m app.seed.reset_password student@example.com`.
* Students can delete their account in Settings. This removes their data, including mock interview records in
  which they were the interviewer. A group is removed with its last member.

The site stores names, email addresses and study activity. Tell your students who runs it.

## Deploy

### Vercel + Neon

Accept Neon's terms in the Vercel marketplace, run `npx vercel login` and `npx vercel link`, and set
`ENVIRONMENT=production`, `SECRET_KEY` and `SIGNUP_CODE` in the Vercel project. Then release with
`SITE_URL=https://your-project.vercel.app ./scripts/deploy_vercel.sh` (migrates, seeds, deploys, checks health).

On serverless hosting the login rate limit is per instance, so use a long random signup code and strong passwords.

Behind a reverse proxy the Docker image sees the proxy's address, so the limit is shared by everyone behind it.
Set `FORWARDED_ALLOW_IPS` to your proxy's address to count real clients. Do not set it to `*` on a server that
clients can reach directly, because they could then fake their address.

### Render

Push to GitHub, then in Render choose **New > Blueprint** and select the repository (`render.yaml`). Enter
`SIGNUP_CODE` when asked. Free Render databases expire after a while; check the current terms.

### Railway

Create a project from the repository (the `Dockerfile` is detected), add PostgreSQL, and set
`ENVIRONMENT=production`, `SECRET_KEY`, `SIGNUP_CODE` and `DATABASE_URL=${{Postgres.DATABASE_URL}}`.

## Tests

```bash
cd backend && pytest
cd frontend && npm run build          # type check and production build
```

To run the tests on PostgreSQL set `TEST_DATABASE_URL`. **The tests erase that database**, so use a throwaway one.

## How the plan and score work

* Every 7th day is revision and assessment. Study days have 3-5 DSA problems, balanced by difficulty, plus core
  CS, an interview question, revision, SQL on alternate days and one optional system design or AI/ML item.
* 90 days covers every Must Do and Important DSA problem. 60 days covers every Must Do.
* **Settings** changes start date, length and target date. Unfinished work is redistributed; completed work,
  notes and custom tasks are kept.
* Completing an item schedules reviews after 1, 3, 7, 14 and 30 days. Hints or solutions add earlier reviews.
* Readiness weights are editable. The score measures preparation, not the chance of being placed.

## Project structure

```
api/index.py              Vercel entry point
backend/app/api           routes
backend/app/services      planner, revision, scoring, statistics
backend/app/models        SQLAlchemy models
backend/app/seed          question bank and seed pipeline
backend/alembic           migrations
backend/tests             pytest suite
frontend/src              React app (pages, components, layouts, hooks, services)
scripts/deploy_vercel.sh  release script
```

### Adding questions in bulk

Add lines to the files in `backend/app/seed/data/`, rebuild the catalog with
`python scripts/build_catalog.py path/to/leetcode.json` (unknown or duplicate problems fail the build), then run
`python -m app.seed.loader`. Seeding updates existing rows and never touches student progress.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
