# Apex Fit AI

Apex Fit AI is an AI-powered fitness coaching web application designed to help users reach their fitness goals efficiently. It offers personalized workout split recommendations (Full Body, PPL, Arnold Split) tailored to user experience, nutrition/macro calculations, adaptive progressive overload tracking, and an intelligent SSE streaming AI chat coach.

## 👀 See it working

- [`examples/screenshots/`](examples/screenshots): the app running locally, captured as it renders: the dashboard, the workout plan, and the AI coach answering a real question.
- [`examples/eval/`](examples/eval): one run of the coach evaluation harness as a table, with the raw JSON beside it.

*The screens come from a local run with a demo account on SQLite. Sign-up needs a Supabase project and the coach chat needs Ollama or a Gemini key; [`examples/README.md`](examples/README.md) records exactly how the run was set up and what is not shown.*

---

## Tech Stack

- **Frontend:** Next.js (App Router, TypeScript, Tailwind CSS)
- **Backend:** FastAPI, SQLAlchemy, PostgreSQL
- **AI Architecture:** Provider abstraction (Ollama & Gemini), token-budgeted context builder with history role filtering, SSE stream with `verified-targets` event, and number fidelity validator.
- **Recommended Local Model:** `qwen2.5:7b` (Requires ~4.7 GB VRAM, suitable for GPUs with 6GB+ VRAM).
- **Database Infrastructure:** Docker Desktop (PostgreSQL 15 bound to `127.0.0.1:5433:5432` for local development only).

---

## Setup & Installation

For the one-command Antigravity / VS Code setup, see [SETUP.md](SETUP.md).
The steps below are for manual setup.

### Prerequisites
- Python 3.10+
- Node.js 22+
- A Supabase project (Auth). The auth screen signs people up and in through
  Supabase, and the API verifies the tokens it issues. Without one, the app
  starts but nobody can get past the login screen.
- Ollama (for local LLM execution) or a Gemini key (for the coach chat)
- Docker Desktop, only if you want PostgreSQL. Leave `DATABASE_URL` unset and
  the API uses a local SQLite file instead.

### 1. Clone Repository
```bash
git clone https://github.com/Saif-Mohamed-47/apex-fit-ai.git
cd apex-fit-ai
```

### 2. Database Setup
Either start the PostgreSQL container:
```bash
docker compose up -d
```
*Note: DB port is bound strictly to `127.0.0.1:5433` for local development security.*

or skip Docker entirely and leave `DATABASE_URL` out of `backend/.env`. The API
then keeps a SQLite file at `backend/apexfit.db`, which is enough to click
through the whole app.

Tables and the Egyptian food table are created the first time the API starts,
so there is no seed step to run. `alembic upgrade head` (from `backend/`) is
only needed for a database that was created by an older version.

### 3. Backend Setup
```bash
cd backend
python -m venv venv

# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

#### Environment Configuration (`backend/.env`):
Copy `backend/.env.example` to `backend/.env`. It documents every variable;
these are the ones the app will not run without:

| Variable | What it is |
| --- | --- |
| `JWT_SECRET` | Signs the API's own tokens. Generate it with `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `SUPABASE_URL` | Your Supabase project URL. Access tokens are verified against its public keys. |
| `SUPABASE_PUBLISHABLE_KEY` | The project's publishable (anon) key. |
| `SUPABASE_SECRET_KEY` | The project's secret key. Server only: never ship it to the frontend. |
| `APP_TIMEZONE` | The day boundary for today's meals, the workout rotation and the daily quota. Use `Africa/Cairo`. |

Optional: `DATABASE_URL` (defaults to SQLite), `LLM_PROVIDER` with
`OLLAMA_BASE_URL`/`OLLAMA_MODEL` or `GEMINI_API_KEY`/`GEMINI_MODEL` (the coach
chat needs one of them), and `NOTIFICATIONS_RUN_TOKEN` (the scheduler sends it
in the `X-Notifications-Token` header; without it `POST /notifications/run`
answers 503 and sends nothing).

#### Start Backend:
```bash
uvicorn app.main:app --reload
```

### 4. Frontend Setup
```bash
cd ../frontend
npm install
cp .env.example .env.local   # then fill in the three values
npm run dev
```
`NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` are the same
project as the backend, and `BACKEND_URL` points at the API
(`http://127.0.0.1:8000`).

Open `http://localhost:3000`. Use `localhost`, not `127.0.0.1`: the dev server
blocks its own hot-reload resources on a different host, and the app looks
broken while it is only the dev server refusing to talk to itself.

Signing up sends a confirmation email. The account is usable only after the
link in that email is opened, so the project needs a working mailer.

Fonts (Geist, Geist Mono, Inter, Tajawal) are stored in `frontend/app/fonts`
and loaded with `next/font/local`, so `npm run build` needs no internet and
never fails on a Google Fonts download.

---

## Running Tests & Evaluations

### Automated Test Suite (Pytest)
Run them from the project root with the backend's virtualenv:
```bash
./backend/venv/bin/python -m pytest -q
```

### AI Coach Evaluation Suite
Ensure Ollama is running, then evaluate a local LLM model across synthetic test fixtures:
```bash
python backend/scripts/eval_coach.py --model qwen2.5:7b --passes 3
```

---

## AI Architecture

1. **Provider Abstraction Layer (`app/ai/providers/`)**:
   - Decoupled `BaseLLMProvider` interface supporting `OllamaProvider` and `GeminiProvider` with typed error handling and configurable retry/backoff parameters.
2. **Context Builder (`app/ai/context_builder.py`)**:
   - Assembles system prompt instructions, user weight/height/experience context, and sliding-window conversation history.
   - Strictly strips any `"system"` role injections from raw conversation history for security.
3. **SSE Streaming (`app/ai_chat.py` & `/chat/stream`)**:
   - Emits a deterministic `verified-targets` event *first* ($t=0.002\text{s}$) containing calculated macros and assigned workout split, before streaming LLM response tokens.
4. **Fidelity Validator (`app/ai/validator.py`)**:
   - Isolates daily nutritional target mentions, normalizes Arabic-Indic digits (`٠١٢٣٤٥٦٧٨٩`), and validates stated protein/calories against context targets.

---

## Known Limitations

- **Cloud Provider (Gemini):** Single-request smoke testing (`smoke_gemini.py`) passed successfully, but multi-pass batch evaluations were inconclusive due to free-tier rate limits (`429 Too Many Requests`) and server capacity errors (`503 Service Unavailable`).
- **Local LLMs:** Models (`llama3:latest`, `aya-expanse:8b`) exhibit minor technique or prompt echo weaknesses; `qwen2.5:7b` is the recommended default.
- **Evaluation Checks:** Evaluators use pattern matching and regex rules; Arabic language quality checks measure script letter ratios.
- **Data Privacy:** When using cloud providers (such as Gemini), user fitness parameters and chat messages cross third-party network boundaries.
