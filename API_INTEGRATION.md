# Kosam LMS – API Integration Guide

## Overview

This document describes the APIs provided by the Kosam LMS backend and how to integrate them with the React frontend (`Kosamlms_Frontend`).

---

## Backend Setup

### 1. Install Dependencies

```bash
cd d:\APP\kosamlms_back
pip install -r requirements.txt
```

### 2. Configure Database

Create `.env` (or use existing) with:

```env
DB_USER=postgres
DB_PASSWORD=123456
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
```

### 3. Seed LMS User (for Login API)

Before using the login API, create an LMS user:

```bash
python -m scripts.seed_lms_user
```

This creates: **testuser** / **Test@123** (matches frontend demo credentials).

### 4. Run Backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8095
```

API base URL: **http://localhost:8095**

---

## Frontend Setup

### 1. API Base URL

`config/config.jsx` already uses `http://localhost:8095` for localhost.  
Override with `.env`:

```env
REACT_APP_API_BASE_URL=http://localhost:8095
```

### 2. Connect Login to API

In `Login.jsx`, change `handleSubmit` to call the backend API:

```javascript
import axios from "axios";
import { URL } from "./api";

const handleSubmit = async (e) => {
  e.preventDefault();
  setError("");
  try {
    const res = await axios.post(URL.USER_LOGIN, form, {
      headers: { "Content-Type": "application/json" },
    });
    localStorage.setItem("authToken", res.data.token);
    localStorage.setItem("privilege", res.data.privilege || "{}");
    localStorage.setItem("username", res.data.user_name);
    navigate("/Dashboard");
    toast.success(res.data.message || "Login successful");
  } catch (err) {
    const msg = err.response?.data?.detail || "Invalid credentials";
    toast.error(msg);
    setError(msg);
  }
};
```

---

## API Endpoints

### Login (matches frontend `URL.USER_LOGIN`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/login/loginUser` | LMS login |
| POST | `/login/create` | Create LMS user (setup) |

**Request Body (login):**
```json
{
  "user_name": "testuser",
  "password": "Test@123"
}
```

**Response:**
```json
{
  "token": "eyJ...",
  "privilege": "{}",
  "user_name": "testuser",
  "message": "Login successful"
}
```

### Other Backend Routers (stubs, ready to implement)

- `/api/auth/*` – OTP/mobile auth
- `/api/profile/*` – Customer profile
- `/api/permissions/*` – Permissions
- `/api/lenders` – Lenders list
- `/api/address` – Address
- `/api/reference` – Reference
- `/api/employment` – Employment
- `/api/selfie` – Selfie
- `/api/account` – Bank account
- `/api/approval` – Loan approval

---

## Frontend API Mapping

| Frontend URL Constant | Expected Path | Backend Status |
|-----------------------|---------------|----------------|
| `USER_LOGIN` | `/login/loginUser` | ✅ Implemented |
| `GET_ALL` | `/customer/get_by_customerId` | ❌ Not in backend (different domain) |
| `COLLECTION_LIST` | `/payment/collectionList` | ❌ Not in backend |
| `OVERDUE_LIST` | `/emi/scheduleList` | ❌ Not in backend |
| `EMPLOYEE_LIST` | `/login/employees` | ❌ Not in backend |
| ... | ... | See `api.jsx` for full list |

**Note:** The Kosam LMS backend (`kosamlms_back`) focuses on the consumer loan journey (auth, profile, bureau, lenders, etc.). The frontend (`Kosamlms_Frontend`) expects many PeDay-style admin APIs (customers, loans, payments, EMI, disbursements, etc.). Those endpoints are not implemented in this backend; they would require a separate PeDay-compatible API service.

---

## Quick Test

1. Start backend: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8095`
2. Seed LMS user: `python -m scripts.seed_lms_user`
3. Test login:
   ```bash
   curl -X POST http://localhost:8095/login/loginUser -H "Content-Type: application/json" -d "{\"user_name\":\"testuser\",\"password\":\"Test@123\"}"
   ```
4. Start frontend: `npm start` (in Kosamlms_Frontend/kosamlms)
5. Use Login with API integration: **testuser** / **Test@123**
