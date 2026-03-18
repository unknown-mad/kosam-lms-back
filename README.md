# kosam-lms-back

# KosamLMS Backend

FastAPI backend for KosamLMS (Loan Management System). Based on KosamApp Backend structure.

## Setup

```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\activate   # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

## Configure

Edit `.env` with your PostgreSQL credentials.

## Run

```bash
# Option 1: Run script (port 8095 - matches frontend)
python run.py

# Option 2: Uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8095
```

**Important:** Use port **8095** – the frontend expects `http://localhost:8095`.

API: http://localhost:8095

## API Examples

### GET /login/employees

List employees with optional filters.

```bash
# List all
curl http://localhost:8095/login/employees

# Filter by userId
curl "http://localhost:8095/login/employees?userId=1"

# Filter by status (1=Active, 0=Inactive)
curl "http://localhost:8095/login/employees?is_active=1"
```

**Query parameters:** `userId`, `userName`, `is_active`
