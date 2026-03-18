# Kosam LMS - Curl Examples (Windows)

On Windows, JSON in curl can fail due to shell quoting. Use one of these methods:

---

## Method 1: JSON from file (most reliable)

```powershell
cd d:\APP\kosamlms_back

# Login
curl.exe -X POST http://127.0.0.1:8095/login/loginUser -H "Content-Type: application/json" -d "@scripts/test_login.json"

# Create user
curl.exe -X POST http://127.0.0.1:8095/login/create -H "Content-Type: application/json" -d "@scripts/test_create_user.json"
```

---

## Method 2: PowerShell with escaped quotes

```powershell
# Login
curl.exe -X POST http://127.0.0.1:8095/login/loginUser -H "Content-Type: application/json" -d "{\"user_name\":\"testuser\",\"password\":\"Test@123\"}"

# Create user
curl.exe -X POST http://127.0.0.1:8095/login/create -H "Content-Type: application/json" -d "{\"user_name\":\"newuser\",\"password\":\"Pass1234\",\"name\":\"New User\",\"email\":\"new@example.com\"}"
```

---

## Method 3: Invoke-RestMethod (PowerShell)

```powershell
# Login
$body = @{ user_name = "testuser"; password = "Test@123" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8095/login/loginUser" -Method Post -Body $body -ContentType "application/json"

# Create user
$body = @{ user_name = "newuser"; password = "Pass1234"; name = "New User"; email = "new@example.com" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8095/login/create" -Method Post -Body $body -ContentType "application/json"
```

---

## Method 4: Git Bash / WSL / Linux

```bash
# Login
curl -X POST http://127.0.0.1:8095/login/loginUser -H "Content-Type: application/json" -d '{"user_name":"testuser","password":"Test@123"}'

# Create user
curl -X POST http://127.0.0.1:8095/login/create -H "Content-Type: application/json" -d '{"user_name":"newuser","password":"Pass1234","name":"New User","email":"new@example.com"}'

# Protected route (replace TOKEN with login response token)
curl -H "Authorization: Bearer TOKEN" http://127.0.0.1:8095/api/me
```

---

## Start backend first

```powershell
cd d:\APP\kosamlms_back
uvicorn app.main:app --reload --host 0.0.0.0 --port 8095
```

## Seed test user

```powershell
python -m scripts.seed_lms_user
```
