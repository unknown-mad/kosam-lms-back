import logging
import traceback
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from .database import engine, Base
from . import model  # noqa: F401 - register models with Base
from .auth import get_current_user
from .routers import login, customer, lender, lsp, underwriting, product, loan

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def _add_lender_columns(conn) -> None:
    """Add lender columns if missing (profile, config, and contact fields)."""
    cols = [
        ("email", "VARCHAR"),
        ("website", "VARCHAR"),
        ("logo_url", "VARCHAR"),
        ("is_active", "INTEGER DEFAULT 1"),
        ("grievance_officer_name", "VARCHAR"),
        ("grievance_officer_mobile", "VARCHAR"),
        ("grievance_officer_email", "VARCHAR"),
        ("loan_amount_min", "INTEGER"),
        ("loan_amount_max", "INTEGER"),
        ("roi_min", "INTEGER"),
        ("roi_max", "INTEGER"),
        ("tenure_min", "INTEGER"),
        ("tenure_max", "INTEGER"),
        ("processing_fee_min", "INTEGER"),
        ("processing_fee_max", "INTEGER"),
        ("bureau_score_min", "INTEGER"),
        ("bureau_score_max", "INTEGER"),
        ("max_dpd_days", "INTEGER"),
        ("max_dpd_amount", "INTEGER"),
        ("spoc_name", "VARCHAR"),
        ("spoc_mobile", "VARCHAR"),
        ("spoc_email", "VARCHAR"),
        ("gst_no", "VARCHAR"),
        ("cin_no", "VARCHAR"),
        ("pan_no", "VARCHAR"),
        ("address_line1", "VARCHAR"),
        ("address_line2", "VARCHAR"),
        ("city", "VARCHAR"),
        ("state", "VARCHAR"),
        ("pincode", "VARCHAR"),
        ("api_username", "VARCHAR"),
        ("api_password", "VARCHAR"),
        ("updated_at", "TIMESTAMP WITH TIME ZONE"),
    ]
    for col, typ in cols:
        conn.execute(text(
            f"ALTER TABLE kosam_uat.lenders ADD COLUMN IF NOT EXISTS {col} {typ}"
        ))


def _add_product_columns(conn) -> None:
    """Add product columns if missing (interest_rate_type, first_loan_amount, increment_per_cycle, max_loan_amount)."""
    cols = [
        ("interest_rate_type", "INTEGER DEFAULT 1"),
        ("first_loan_amount", "INTEGER DEFAULT 5000"),
        ("increment_per_cycle", "INTEGER DEFAULT 5000"),
        ("max_loan_amount", "INTEGER"),
    ]
    for col, typ in cols:
        conn.execute(text(
            f"ALTER TABLE kosam_uat.products ADD COLUMN IF NOT EXISTS {col} {typ}"
        ))
    conn.execute(text(
        "ALTER TABLE kosam_uat.product_bureau_fee_buckets ADD COLUMN IF NOT EXISTS interest_rate FLOAT"
    ))


def _add_journey_columns(conn) -> None:
    """Add new journey columns if missing (create_all does not alter existing tables)."""
    cols = [
        "banking_completed",  # ensure it exists (legacy tables may lack it)
        "loan_offer_completed", "loan_detail_completed", "kyc_completed",
        "selfie_completed", "address_completed", "reference_completed",
        "account_completed", "employment_completed", "emandate_completed", "e_sign_completed",
    ]
    for c in cols:
        conn.execute(text(
            f"ALTER TABLE kosam_uat.user_journey_status ADD COLUMN IF NOT EXISTS {c} INTEGER DEFAULT 0"
        ))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create schema and table on startup."""
    logger.info("KosamLMS %s - /customer/get_by_customerId and /login/employees registered", BUILD_ID)
    logger.info("Creating schema kosam_uat and table contacts...")
    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE SCHEMA IF NOT EXISTS kosam_uat"))
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(_add_lender_columns)
            await conn.run_sync(_add_product_columns)
            await conn.run_sync(_add_journey_columns)
        logger.info("SUCCESS: Schema kosam_uat and table contacts created. Data saves to: postgres.kosam_uat.contacts")
    except Exception as e:
        logger.error("FAILED to create table: %s", e)
        traceback.print_exc()
        raise
    yield


app = FastAPI(title="KosamLMS Backend API", lifespan=lifespan)
BUILD_ID = "2026-03-08-customer-fix"


# Register routes FIRST (before middleware) to avoid 404
from .routers.login import get_employees
from .routers.customer import get_customer_list
from .database import get_db
from fastapi import Query
from sqlalchemy.ext.asyncio import AsyncSession


@app.get("/customer/get_by_customerId")
@app.get("/list-customers")
@app.get("/customers")
@app.get("/customer/list")
async def _customers(
    page: int = Query(0, ge=0),
    size: int = Query(10, ge=1, le=100),
    customer_id: int | None = Query(None),
    pan_number: str | None = Query(None),
    phone_number: str | None = Query(None),
    status: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await get_customer_list(page=page, size=size, customer_id=customer_id, pan_number=pan_number, phone_number=phone_number, status=status, db=db)


@app.get("/list-employees")
@app.get("/employees")
@app.get("/login/employees")
async def _employees(
    userId: int | None = Query(None),
    userName: str | None = Query(None),
    is_active: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await get_employees(userId=userId, userName=userName, is_active=is_active, db=db)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    """Return clear validation error messages for LMS user create and other endpoints."""
    errors = exc.errors()
    details = []
    for e in errors:
        loc = [str(x) for x in e.get("loc", []) if x not in ("body",)]
        field = loc[-1] if loc else "body"
        msg = e.get("msg", "Invalid value")
        details.append({"field": field, "message": msg})
    detail_str = "; ".join(f"{d['field']}: {d['message']}" for d in details)
    return JSONResponse(
        status_code=422,
        content={"detail": detail_str, "errors": details},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "type": type(exc).__name__},
    )


app.include_router(login.router)
app.include_router(customer.router)
app.include_router(lender.router)
app.include_router(lsp.router)
app.include_router(underwriting.router)
app.include_router(product.router)
app.include_router(loan.router)


@app.get("/api/me", dependencies=[Depends(get_current_user)])
async def get_me(current_user: dict = Depends(get_current_user)):
    """Protected route - requires JWT token."""
    return {"user_name": current_user.get("user_name"), "id": current_user.get("id")}


@app.get("/")
def read_root():
    return {
        "message": "Hello from KosamLMS Backend!",
        "docs": "http://localhost:8095/docs",
        "endpoints": {
            "login": "POST /login/loginUser",
            "employees": "GET /login/employees",
            "create_user": "POST /login/create",
            "status": "GET /status",
        },
    }


@app.get("/status")
def status():
    return {"status": "ok", "database": "postgres", "schema": "kosam_uat", "table": "contacts"}


@app.get("/version")
def version():
    """Returns build ID - confirms server has latest code."""
    return {"build": BUILD_ID, "employees_route": "GET /login/employees or GET /employees"}


@app.get("/schema/kosam_uat")
async def show_schema_data():
    """Show tables and row counts in kosam_uat schema."""
    async with engine.connect() as conn:
        tables_result = await conn.execute(
            text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'kosam_uat'
                ORDER BY table_name
            """)
        )
        tables = [row[0] for row in tables_result.fetchall()]

        data = {"schema": "kosam_uat", "database": "postgres", "tables": {}}
        for table in tables:
            count_result = await conn.execute(
                text("SELECT COUNT(*) FROM kosam_uat.{}".format(table))
            )
            count = count_result.scalar()
            if isinstance(count, tuple):
                count = count[0]
            rows_result = await conn.execute(
                text("SELECT * FROM kosam_uat.{}".format(table))
            )
            rows = [dict(row._mapping) for row in rows_result.fetchall()]
            data["tables"][table] = {"count": count, "rows": rows}
        await conn.commit()
    return data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8095,
        reload=True,
    )
