# Employee List API - Postman Test

## Issue
`GET /login/employees` returns 404 if the server is running **old code**.

## Fix: Restart the server

1. **Stop** the current server (Ctrl+C in the terminal)
2. **Start** again on port 8095:
   ```powershell
   cd d:\APP\kosamlms_back
   python run.py
   ```
   You should see in the log: `KosamLMS 2026-03-08-employees-fix - GET /login/employees and GET /employees registered`

3. In **Postman**, try these URLs:

| Method | URL | Expected |
|--------|-----|----------|
| GET | `http://localhost:8095/version` | `{"build":"2026-03-08-employees-fix",...}` |
| GET | `http://localhost:8095/login/employees` | JSON array of employees |
| GET | `http://localhost:8095/employees` | Same as above (fallback path) |

If `/version` returns the build ID but `/login/employees` still 404s, something else is wrong. If `/version` returns 404, the server is still running old code - restart again.
