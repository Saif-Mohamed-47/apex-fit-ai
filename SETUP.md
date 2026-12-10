# Run Apex Fit locally

You need Python 3.10+ with `venv`, Node.js 22+ with npm, and a Supabase project.
Docker and PostgreSQL are not needed for local development.

## 1. Open the repo and run it

Open the repo root in Antigravity or VS Code. Use **Terminal → Run Build Task**
(`Ctrl+Shift+B` on Windows/Linux, `Cmd+Shift+B` on macOS), then **Run Apex Fit** if
prompted. From a terminal, run `./dev.sh` on macOS/Linux or
`powershell -NoProfile -ExecutionPolicy Bypass -File .\dev.ps1` on Windows.
F5 is also available with the recommended Python Debugger extension.

The first run creates `backend/.env` and `frontend/.env.local` and stops with a
list of the values you need to fill in. These files are ignored by Git.

## 2. Fill in the local env files

In Supabase, use your project's **Connect** dialog for the project URL and
**Settings → API Keys** for the keys. Use the same project in both files.

| File | Variable | Paste |
| --- | --- | --- |
| `backend/.env` | `SUPABASE_URL` | Supabase project URL |
| `backend/.env` | `SUPABASE_PUBLISHABLE_KEY` | Supabase publishable key |
| `backend/.env` | `SUPABASE_SECRET_KEY` | Supabase secret key (backend only) |
| `frontend/.env.local` | `NEXT_PUBLIC_SUPABASE_URL` | Same project URL |
| `frontend/.env.local` | `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Same publishable key |
| `backend/.env` | `GEMINI_API_KEY` | Optional for startup. For Gemini coach chat, get your key from [Google AI Studio](https://aistudio.google.com/app/apikey). |

The launcher generates `JWT_SECRET` for you. Keep `APP_TIMEZONE=Africa/Cairo`
unless you want a different day boundary. Leave `DATABASE_URL=` empty to use
SQLite. The API creates `backend/apexfit.db` and its tables on first startup.

## 3. Run the same task again

The launcher creates the Python environment, installs the Python and npm
dependencies if needed, and starts both servers. Once they're ready, it opens
`http://localhost:3000`. Press `Ctrl+C` in the run terminal to stop both.

- **Missing required setting:** the launcher names the variable and file and
  stops before starting the servers. Without `GEMINI_API_KEY`, you can still
  start the app, but Gemini chat won't work.
- **Port 3000 or 8000 already in use:** stop the other app using the port and
  rerun the task.
