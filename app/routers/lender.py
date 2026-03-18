"""Lender CRUD API - list and create lenders."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import Lender, LSPConfig
from ..auth import get_current_user

router = APIRouter(
    prefix="/lenders",
    tags=["lenders"],
    dependencies=[Depends(get_current_user)],
)


class LenderCreate(BaseModel):
    lender_name: str
    email: str | None = None
    website: str | None = None
    logo_url: str | None = None
    is_active: int | None = 1

    # Grievance officer
    grievance_officer_name: str | None = None
    grievance_officer_mobile: str | None = None
    grievance_officer_email: str | None = None

    # Loan configuration
    loan_amount_min: int | None = None
    loan_amount_max: int | None = None
    roi_min: int | None = None
    roi_max: int | None = None
    tenure_min: int | None = None
    tenure_max: int | None = None
    bureau_score_min: int | None = None
    bureau_score_max: int | None = None
    max_dpd_days: int | None = None
    max_dpd_amount: int | None = None
    processing_fee_min: int | None = None
    processing_fee_max: int | None = None

    # SPOC
    spoc_name: str | None = None
    spoc_mobile: str | None = None
    spoc_email: str | None = None

    # Credentials (External API)
    api_username: str | None = None
    api_password: str | None = None

    # Legal / registration
    gst_no: str | None = None
    cin_no: str | None = None
    pan_no: str | None = None

    # Address
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None
    # Optional LSP rule to create with lender
    add_lsp_rule: bool = False
    min_bureau_score: int = 650
    max_bureau_score: int = 900
    available_limit_min: int = 0
    available_limit_max: int = 500000
    priority: int = 1


class LenderUpdate(BaseModel):
    lender_name: str | None = None
    email: str | None = None
    website: str | None = None
    logo_url: str | None = None
    is_active: int | None = None

    # Grievance officer
    grievance_officer_name: str | None = None
    grievance_officer_mobile: str | None = None
    grievance_officer_email: str | None = None

    # Loan configuration
    loan_amount_min: int | None = None
    loan_amount_max: int | None = None
    roi_min: int | None = None
    roi_max: int | None = None
    tenure_min: int | None = None
    tenure_max: int | None = None
    bureau_score_min: int | None = None
    bureau_score_max: int | None = None
    max_dpd_days: int | None = None
    max_dpd_amount: int | None = None
    processing_fee_min: int | None = None
    processing_fee_max: int | None = None

    # SPOC
    spoc_name: str | None = None
    spoc_mobile: str | None = None
    spoc_email: str | None = None

    # Credentials (External API)
    api_username: str | None = None
    api_password: str | None = None

    # Legal / registration
    gst_no: str | None = None
    cin_no: str | None = None
    pan_no: str | None = None

    # Address
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    state: str | None = None
    pincode: str | None = None


@router.get("")
@router.get("/list")
async def list_lenders(
    db: AsyncSession = Depends(get_db),
):
    """List all lenders."""
    result = await db.execute(select(Lender).order_by(Lender.id))
    lenders = result.scalars().all()
    return [
        {
            "id": l.id,
            "lender_name": l.lender_name,
            "email": l.email or "",
            # Mobile not used in listing payload (kept blank)
            "mobile": "",
            # For lender listing table
            "status": "Active" if (l.is_active or 0) == 1 else "Inactive",
            "createdDate": l.created_at.isoformat() if l.created_at else "",
            "updatedDate": l.updated_at.isoformat() if getattr(l, "updated_at", None) else "",
        }
        for l in lenders
    ]


@router.post("")
@router.post("/create")
async def create_lender(
    payload: LenderCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new lender with full profile and loan configuration.

    Also optionally creates an LSP rule for this lender.
    """
    lender = Lender(
        lender_name=payload.lender_name,
        email=payload.email,
        website=payload.website,
        logo_url=payload.logo_url,
        is_active=payload.is_active or 1,

        grievance_officer_name=payload.grievance_officer_name,
        grievance_officer_mobile=payload.grievance_officer_mobile,
        grievance_officer_email=payload.grievance_officer_email,

        loan_amount_min=payload.loan_amount_min,
        loan_amount_max=payload.loan_amount_max,
        roi_min=payload.roi_min,
        roi_max=payload.roi_max,
        tenure_min=payload.tenure_min,
        tenure_max=payload.tenure_max,
        processing_fee_min=payload.processing_fee_min,
        processing_fee_max=payload.processing_fee_max,
        bureau_score_min=payload.bureau_score_min,
        bureau_score_max=payload.bureau_score_max,
        max_dpd_days=payload.max_dpd_days,
        max_dpd_amount=payload.max_dpd_amount,

        spoc_name=payload.spoc_name,
        spoc_mobile=payload.spoc_mobile,
        spoc_email=payload.spoc_email,

        gst_no=payload.gst_no,
        cin_no=payload.cin_no,
        pan_no=payload.pan_no,

        address_line1=payload.address_line1,
        address_line2=payload.address_line2,
        city=payload.city,
        state=payload.state,
        pincode=payload.pincode,

        api_username=payload.api_username,
        api_password=payload.api_password,
    )
    db.add(lender)
    await db.flush()

    lsp_id = None
    if payload.add_lsp_rule:
        cfg = LSPConfig(
            min_bureau_score=payload.min_bureau_score,
            max_bureau_score=payload.max_bureau_score,
            available_limit_min=payload.available_limit_min,
            available_limit_max=payload.available_limit_max,
            lender_id=lender.id,
            priority=payload.priority,
            is_active=1,
        )
        db.add(cfg)
        await db.flush()
        lsp_id = cfg.id

    await db.commit()
    await db.refresh(lender)
    return {
        "message": "Lender created successfully" + (" and lender rule added" if lsp_id else ""),
        "id": lender.id,
        "lender_name": lender.lender_name,
        "lsp_config_id": lsp_id,
    }


@router.put("/{lender_id}")
@router.put("/{lender_id}/update")
async def update_lender(
    lender_id: int,
    payload: LenderUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update lender fields (used by Lender View page -> Save Lender)."""
    result = await db.execute(select(Lender).where(Lender.id == lender_id))
    lender = result.scalar_one_or_none()
    if not lender:
        raise HTTPException(status_code=404, detail=f"Lender id {lender_id} not found")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(lender, k, v)

    await db.commit()
    await db.refresh(lender)
    return {"message": "Lender updated successfully", "id": lender.id, "lender_name": lender.lender_name}


@router.get("/{lender_id}")
async def get_lender_details(
    lender_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete lender configuration for a single lender.

    Returns:
    - Core lender profile & contact info
    - Loan configuration (limits, ROI, tenure, bureau/DPD)
    - SPOC and legal details
    - Any LSP rules linked to this lender (from LSPConfig)
    """
    # Core lender
    result = await db.execute(select(Lender).where(Lender.id == lender_id))
    lender = result.scalar_one_or_none()
    if not lender:
        raise HTTPException(status_code=404, detail=f"Lender id {lender_id} not found")

    # LSP rules for this lender
    lsp_result = await db.execute(
        select(LSPConfig).where(LSPConfig.lender_id == lender.id).order_by(LSPConfig.priority)
    )
    lsp_rules = lsp_result.scalars().all()

    return {
        "id": lender.id,
        "lender_name": lender.lender_name,
        "email": lender.email or "",
        "website": lender.website or "",
        "logo_url": lender.logo_url or "",
        "is_active": lender.is_active,

        # Grievance officer
        "grievance_officer_name": lender.grievance_officer_name or "",
        "grievance_officer_mobile": lender.grievance_officer_mobile or "",
        "grievance_officer_email": lender.grievance_officer_email or "",

        # Loan configuration
        "loan_amount_min": lender.loan_amount_min,
        "loan_amount_max": lender.loan_amount_max,
        "roi_min": lender.roi_min,
        "roi_max": lender.roi_max,
        "tenure_min": lender.tenure_min,
        "tenure_max": lender.tenure_max,
        "processing_fee_min": lender.processing_fee_min,
        "processing_fee_max": lender.processing_fee_max,
        "bureau_score_min": lender.bureau_score_min,
        "bureau_score_max": lender.bureau_score_max,
        "max_dpd_days": lender.max_dpd_days,
        "max_dpd_amount": lender.max_dpd_amount,

        # SPOC
        "spoc_name": lender.spoc_name or "",
        "spoc_mobile": lender.spoc_mobile or "",
        "spoc_email": lender.spoc_email or "",

        # Legal / registration
        "gst_no": lender.gst_no or "",
        "cin_no": lender.cin_no or "",
        "pan_no": lender.pan_no or "",

        # Address
        "address_line1": lender.address_line1 or "",
        "address_line2": lender.address_line2 or "",
        "city": lender.city or "",
        "state": lender.state or "",
        "pincode": lender.pincode or "",

        # Credentials (External API)
        "api_username": lender.api_username or "",
        "api_password": lender.api_password or "",

        "createdDate": lender.created_at.isoformat() if lender.created_at else "",
        "updatedDate": lender.updated_at.isoformat() if getattr(lender, "updated_at", None) else "",

        "lspRules": [
            {
                "id": r.id,
                "min_bureau_score": r.min_bureau_score,
                "max_bureau_score": r.max_bureau_score,
                "available_limit_min": r.available_limit_min,
                "available_limit_max": r.available_limit_max,
                "priority": r.priority,
                "is_active": r.is_active,
            }
            for r in lsp_rules
        ],
    }
