"""
Compatibility entrypoint so `uvicorn main:app` runs the real FastAPI app.

Your actual application (with models and schema creation) lives in `app.main`.
This file simply re-exports that `app` so existing commands like
`uvicorn main:app --reload --host 0.0.0.0 --port 8000` work correctly.
"""

from app.main import app  # noqa: F401

