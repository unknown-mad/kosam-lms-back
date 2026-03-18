"""LSP: Lender Selection Process - bureau score -> available limit -> assign to borrower."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import (
    BureauScore,
    Lender,
    LenderAssignment,
    LSPConfig,
    Profile,
)
from ..auth import get_current_user

router = APIRouter(
    prefix="/lsp",
    tags=["lsp"],
    dependencies=[Depends(get_current_user)],
)


class LSPConfigCreate(BaseModel):
    min_bureau_score: int = 0
    max_bureau_score: int = 900
    available_limit_min: int = 0
    available_limit_max: int = 500000
    lender_id: int
    priority: int = 1
    is_active: int = 1


@router.get("/config")
async def get_lsp_config(
    db: AsyncSession = Depends(get_db),
):
    """List all LSP rules ordered by priority."""
    result = await db.execute(
        select(LSPConfig, Lender.lender_name)
        .join(Lender, LSPConfig.lender_id == Lender.id)
        .where(LSPConfig.is_active == 1)
        .order_by(LSPConfig.priority, LSPConfig.min_bureau_score.desc())
    )
    rows = result.all()
    return [
        {
            "id": r[0].id,
            "min_bureau_score": r[0].min_bureau_score,
            "max_bureau_score": r[0].max_bureau_score,
            "available_limit_min": r[0].available_limit_min,
            "available_limit_max": r[0].available_limit_max,
            "lender_id": r[0].lender_id,
            "lender_name": r[1],
            "priority": r[0].priority,
            "is_active": r[0].is_active,
        }
        for r in rows
    ]


@router.post("/config")
async def create_lsp_config(
    payload: LSPConfigCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create LSP rule."""
    lender_result = await db.execute(select(Lender).where(Lender.id == payload.lender_id))
    lender = lender_result.scalar_one_or_none()
    if not lender:
        raise HTTPException(status_code=404, detail=f"Lender {payload.lender_id} not found")
    config = LSPConfig(
        min_bureau_score=payload.min_bureau_score,
        max_bureau_score=payload.max_bureau_score,
        available_limit_min=payload.available_limit_min,
        available_limit_max=payload.available_limit_max,
        lender_id=payload.lender_id,
        priority=payload.priority,
        is_active=payload.is_active,
    )
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return {"message": "LSP config created", "id": config.id}


@router.post("/run")
async def run_lsp_for_customer(
    customer_id: int = Query(..., description="Customer ID"),
    loan_id: int | None = Query(None, description="Loan ID (optional, used for assignment)"),
    db: AsyncSession = Depends(get_db),
):
    """
    LSP logic: 1) Check bureau score, 2) Check available limit, 3) Assign lender to borrower.
    Uses customer_id for bureau; if loan_id is provided, it is stored on the lender assignment.
    Returns assignment result or error.
    """
    profile_result = await db.execute(select(Profile).where(Profile.id == customer_id))
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")

    bureau_result = await db.execute(
        select(BureauScore)
        .where(BureauScore.customer_id == customer_id)
        .order_by(BureauScore.id.desc())
        .limit(1)
    )
    bureau = bureau_result.scalar_one_or_none()
    if not bureau:
        raise HTTPException(status_code=400, detail="Bureau score not found for this customer")
    if bureau.approved != 1:
        raise HTTPException(status_code=400, detail="Bureau not approved for this customer")
    score = bureau.score

    config_result = await db.execute(
        select(LSPConfig, Lender)
        .join(Lender, LSPConfig.lender_id == Lender.id)
        .where(LSPConfig.is_active == 1)
        .where(LSPConfig.min_bureau_score <= score)
        .where(LSPConfig.max_bureau_score >= score)
        .order_by(LSPConfig.priority, LSPConfig.available_limit_max.desc())
    )
    configs = config_result.all()
    if not configs:
        raise HTTPException(
            status_code=400,
            detail=f"No LSP rule matches bureau score {score}. Configure score ranges in LSP Config.",
        )

    config, lender = configs[0]
    available_limit = config.available_limit_max
    if available_limit < config.available_limit_min:
        available_limit = config.available_limit_min
    if lender.loan_amount_max < available_limit:
        available_limit = lender.loan_amount_max
    if lender.loan_amount_min > available_limit:
        raise HTTPException(
            status_code=400,
            detail=f"Available limit {available_limit} below lender min {lender.loan_amount_min}",
        )

    q_existing = select(LenderAssignment).where(LenderAssignment.status == "accepted")
    if loan_id is not None:
        q_existing = q_existing.where(LenderAssignment.loan_id == loan_id)
    else:
        q_existing = q_existing.where(LenderAssignment.customer_id == customer_id)
    existing = await db.execute(q_existing)
    if existing.scalar_one_or_none():
        return {
            "message": "Customer already has accepted lender assignment",
            "customer_id": customer_id,
            "loan_id": loan_id,
            "bureau_score": score,
            "available_limit": available_limit,
            "assigned": False,
        }

    assignment = LenderAssignment(
        user_mobile=profile.user_mobile,
        customer_id=customer_id,
        loan_id=loan_id,
        lender_id=lender.id,
        name=profile.full_name,
        lender_name=lender.lender_name,
        roi_min=float(lender.roi_min),
        roi_max=float(lender.roi_max),
        loan_amount_min=lender.loan_amount_min,
        loan_amount_max=available_limit,
        tenure_min_months=lender.tenure_min,
        tenure_max_months=lender.tenure_max,
        status="pending",
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    return {
        "message": "Lender assigned to borrower successfully",
        "customer_id": customer_id,
        "loan_id": loan_id,
        "bureau_score": score,
        "available_limit": available_limit,
        "lender_id": lender.id,
        "lender_name": lender.lender_name,
        "assignment_id": assignment.id,
        "assigned": True,
    }
