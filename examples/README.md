# examples — the app running

These files come from Apex Fit AI running locally on 2026-12-11, not from a mock-up: the FastAPI backend on
SQLite, the Next.js frontend on `localhost:3000`, a demo account created through the app's own `POST /users/`
and signed in through `POST /login`, and data entered through the app's own endpoints.

| File | What it shows |
| --- | --- |
| [`screenshots/dashboard.png`](screenshots/dashboard.png) | `/dashboard`: the level panel, the 2,886 kcal target split into 141 g protein / 405 g carbs / 78 g fat, and today's Push session |
| [`screenshots/workout-plan.png`](screenshots/workout-plan.png) | The training section of `/dashboard`: the Push / Pull / Legs tabs, each exercise with its sets, reps, suggested weight, technique cue and swap options |
| [`screenshots/coach-chat.png`](screenshots/coach-chat.png) | The AI coach answering a real question. The "أرقامك المعتمدة" card is filled from the API, and the reply is a live Gemini completion streamed over `/chat/stream` |
| [`eval/eval-summary.md`](eval/eval-summary.md) | One run of `backend/scripts/eval_coach.py` as a table |
| [`eval/eval_results_gemini-flash-lite-latest.json`](eval/eval_results_gemini-flash-lite-latest.json) | The raw JSON that table was built from |
| [`run-log.txt`](run-log.txt) | The harness output, verbatim |

## How the screens were produced

- Backend: `uvicorn app.main:app` with `DATABASE_URL` empty (SQLite), `APP_TIMEZONE=Africa/Cairo`, no Supabase
  project configured.
- Frontend: `next dev` with `BACKEND_URL=http://127.0.0.1:8000`.
- The demo account (`demo.trainee@example.com`, display name "Nour Hassan") is a test account, not a person. It was
  created through `POST /users/` and its session token came from `POST /login`, which is the API's own local-password
  path. The sign-in screen in the browser talks to Supabase instead, and no Supabase project was available here, so the
  browser session was opened with that token.
- The numbers on the screens are computed by the app from data entered through its API: six weekly weight entries
  (81.2 kg down to 78.5 kg), three meals logged today, and five bench / incline / cable-fly sets.
- The coach reply came from Gemini (`gemini-flash-lite-latest`) through the configured provider chain.

## What is not shown here, and why

- **Sign-up and sign-in screens.** They call Supabase Auth directly and need a Supabase project URL and keys. Without
  one the app starts but nobody gets past the login screen.
- **Payments and the coach portal.** They need a coach account, an admin-approved license and a payment rail.
- **Notification runs.** `POST /notifications/run` answers 503 without `NOTIFICATIONS_RUN_TOKEN`, so the scheduler
  sends nothing by design.
