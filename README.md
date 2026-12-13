# Foodie's Restaurant Website

Foodie's is a restaurant ordering and reservation project. The customer
website and admin screens use HTML, CSS, and JavaScript. Flask serves
the pages and API. The backend uses PostgreSQL and Supabase Authentication.

## Run locally on Windows

Open PowerShell in the folder containing `run.py` and `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `.env` beside `run.py`. Configure `DATABASE_URL`, `SUPABASE_URL`,
`SUPABASE_KEY`, and `SECRET_KEY` for your team's project. Keep credentials
out of Git. The browser configuration in `js/supabase.js` must refer to
the same Supabase project and use a browser-safe publishable key.

Start Flask:

```powershell
.\.venv\Scripts\python.exe run.py
```

## Local pages and checks

| Purpose | URL |
| --- | --- |
| Customer homepage | http://127.0.0.1:5000/templates/index.html |
| Customer menu | http://127.0.0.1:5000/templates/menu.html |
| Dish details | http://127.0.0.1:5000/templates/food-details.html |
| Admin dashboard | http://127.0.0.1:5000/admin/dashboard.html |
| Database connectivity | http://127.0.0.1:5000/api/health |
| Public menu API | http://127.0.0.1:5000/api/menu/ |

## Project folders

- `templates/` — customer pages served by Flask.
- `admin/` — admin pages served by Flask.
- `js/` and `css/` — browser scripts and styles.
- `backend/routes/` — Flask API endpoints.
- `backend/services/` — application logic.
- `backend/models/` — SQLAlchemy models and data access.
- `database/` — database connection, schema reference, and diagnostics.
- `tests/` — backend tests.

## Diagnose an empty menu

Run this read-only command from the project root:

```powershell
.\.venv\Scripts\python.exe -m database.restaurent
```

Check the available dish count, then inspect `/api/menu/`.
A successful response with an empty `foods` list is different from
an HTTP error. If the API returns dishes but the page fails, check the
browser's Network and Console tabs.