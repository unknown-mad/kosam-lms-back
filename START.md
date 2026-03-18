# Kosam LMS Backend - How to Start

## 1. Stop any existing backend

Press `Ctrl+C` in any terminal running uvicorn.

## 2. Start backend on port 8095 (required for frontend)

```powershell
cd d:\APP\kosamlms_back
python run.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8095 (Press CTRL+C to quit)
INFO:     Application startup complete.
```

## 3. Test

**PowerShell:**
```powershell
# Health check
Invoke-RestMethod -Uri "http://localhost:8095/status" -Method Get

# List employees
Invoke-RestMethod -Uri "http://localhost:8095/login/employees" -Method Get
```

**Browser:** Open http://localhost:8095/docs for Swagger UI.

## 4. Seed test user (before login)

```powershell
python -m scripts.seed_lms_user
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Port 8000 instead of 8095 | Use `python run.py` (not plain `uvicorn`) |
| "Not Found" on /login/employees | Restart backend with `python run.py` |
| Frontend can't connect | Ensure backend runs on **8095** |
