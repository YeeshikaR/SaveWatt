# SaveWatt

SaveWatt estimates household appliance energy use separately from electricity-bill meter units, calculates costs and savings in Python, and provides recommendations and a weekly plan.

## Backend (FastAPI)

The backend is in `backend/`. Python 3.11+ is recommended.

### Task 1 — install and start the API

From the repository root in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

`GET /` reports the service name, `GET /api/health` returns `{"status":"healthy"}`, and interactive API documentation is available at `http://localhost:8000/docs`. Local development allows the Vite origins `http://localhost:5173` and `http://127.0.0.1:5173`.

### Task 2 — energy calculation and tests

`backend/calculator.py` exposes `calculate_energy(watts, hours, days=30, quantity=1)`, `calculate_cost(units, tariff)`, and `calculate_savings(watts, hours_reduced, days=30, quantity=1, tariff=0)`.

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

The 2,000 W heater at 4 hours/day for 30 days calculates to **240 kWh** and **Rs 1,920** at Rs 8/kWh.

### API endpoints

- `POST /api/bills/upload` accepts PDF, PNG, or JPG up to 5 MB. PDF text is extracted when available; image uploads return editable, empty bill fields for manual review.
- `GET /api/bills/{bill_id}/download` returns a five-minute Supabase signed URL after looking up that household's stored bill.
- `POST /api/appliances` accepts `{ "appliances": [...] }`.
- `POST /api/analyze` calculates bill and appliance figures independently, creates recommendations, and stores an analysis.
- `POST /api/recommendations` integrates Member 3's Gemini module when available; rule-based recommendations are used if the module fails. Send the `analysis_id` returned by `/api/analyze` to update that analysis instead of creating duplicate history.
- `POST /api/simulate` accepts appliance `hours` (new daily hours) and optional `original_hours`; savings are calculated by Python.
- `PATCH /api/weekly-plans/{task_id}` stores weekly-task completion.
- `GET /api/history` returns saved analyses for the demo household.
- `GET /api/health` reports API health.

### Supabase setup

Apply [`backend/schema.sql`](backend/schema.sql) in the Supabase SQL editor. It creates `users`, `bills`, `appliances`, `analyses`, `recommendations`, and `weekly_plans`, and enables row-level security. The MVP runs locally with process-local storage when Supabase environment variables are unset; that data is not durable and is not shared across processes.

Configure `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, and `SUPABASE_BUCKET=bills` on the backend. Create the `bills` bucket as **private** in the Supabase dashboard. The service key bypasses RLS and must never be exposed to the frontend or committed. The MVP uses one configured `DEMO_USER_ID`. Before storing real users, add Supabase Auth token verification and owner-scoped RLS policies (illustrated in the SQL comments); do not use the single-household identity for real-user data.

### Private Supabase Storage

The backend validates the extension, MIME type, file signature, and 5 MB limit before upload. It stores files in the private `bills` bucket under `{user_id}/{bill_id}.{pdf|png|jpg}` and issues short-lived signed URLs only. A temporary local file is provided to `bill_parser.parse_bill()` and removed immediately afterward. If Storage upload fails, parsing still proceeds and the response contains `storage_error`; the frontend displays that notice while allowing bill verification.

Keep the Supabase service key only in backend environment settings. The MVP uses one demo household. For real users, configure Supabase Auth and Storage/database RLS policies scoped to authenticated user IDs; never trust a client-supplied user ID.

### Member 3 integration

Put `bill_parser.py` and `gemini_ai.py` in `backend/`. The parser must expose `parse_bill(file_path)`. The recommendation module must expose `generate_recommendations(household, calc_results)` and return suggested hour reductions; any AI-provided rupee values are ignored. Python computes `estimated_savings` using the appliance wattage, reduction, days, quantity, and tariff.

### Render deployment

Create a Render Web Service with **Root Directory** `backend`, **Build Command** `pip install -r requirements.txt`, and **Start Command**:

```text
uvicorn main:app --host 0.0.0.0 --port $PORT
```

Set `APP_ENV=production`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET=bills`, and `FRONTEND_ORIGINS` (the exact deployed Vercel origin, comma-separated if needed) in the Render dashboard. Keep the Supabase service key in Render's environment settings, not in the frontend or repository. Production fails clearly if Supabase persistence is not configured.

## Frontend

The Vercel app is in `frontend/`. Follow [`frontend/README.md`](frontend/README.md) for local setup and frontend deployment.