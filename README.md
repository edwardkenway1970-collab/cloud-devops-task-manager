# Cloud-Based Task Management System

Cloud Computing course project: a Flask and SQLite application with task CRUD, completion tracking and dashboard statistics. Deployment automation will be added in subsequent phases.

## Run locally on Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000/. Use sample tasks only; this is a shared demo application, not a private task service. The SQLite file is created automatically under `instance/` by default. `DATABASE_PATH` and `APP_VERSION` can be configured as environment variables. `/health` and `/version` support deployment checks.


Testing: Automated tests must pass before deployment.

Deployment: Both CI/CD pipelines will deploy the application to Microsoft Azure.

