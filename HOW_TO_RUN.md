# KosamLMS Backend - How to Run (Port 8095)

## Problem
Employee list and Customer list return `{"detail": "Not Found"}` when an **old server process** is still running.

## Fix: Clean Restart

### Step 1: Kill old processes on port 8095
```powershell
Get-Process python* | Stop-Process -Force -ErrorAction SilentlyContinue
```
Or double-click **START.bat** which kills port 8095 and starts fresh.

### Step 2: Start backend
```powershell
cd d:\APP\kosamlms_back
python run.py
```
Wait for: `Uvicorn running on http://0.0.0.0:8095` and `Application startup complete`

### Step 3: Test in Postman (port 8095)
| URL | Expected |
|-----|----------|
| GET http://localhost:8095/ | `{"message":"Hello from KosamLMS Backend!"}` |
| GET http://localhost:8095/version | `{"build":"2026-03-08-customer-fix",...}` |
| GET http://localhost:8095/list-employees | JSON array of employees |
| GET http://localhost:8095/list-customers | JSON array of customers |
| GET http://localhost:8095/customers | Same as list-customers |

### Step 4: Restart frontend
```powershell
cd d:\APP\Kosamlms_Frontend\kosamlms
npm start
```
Frontend uses `REACT_APP_API_BASE_URL=http://localhost:8095`.

---

**If still 404:** Kill all Python processes, then run `python run.py` again. Use `netstat -ano | findstr :8095` to verify nothing else is on 8095.
