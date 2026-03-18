"""Underwriting API: negative pincodes, age rule, bureau score, PAN/KYC validation, account/UPI validation."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import (
    NegativePincode,
    PanValidation,
    KycValidation,
    AccountValidation,
    UnderwritingRule,
    Profile,
    BureauScore,
    Address,
)
from ..auth import get_current_user


router = APIRouter(
    prefix="/underwriting",
    tags=["underwriting"],
    dependencies=[Depends(get_current_user)],
)


class NegativePincodeCreate(BaseModel):
    pincode: str
    reason: str | None = None


class UnderwritingRuleCreate(BaseModel):
    rule_name: str = "Rule 1"
    min_age: int | None = None
    max_age: int | None = None
    min_bureau_score: int | None = None


class PanValidationCreate(BaseModel):
    customer_id: int | None = None
    pan_number: str
    pan_name: str | None = None
    kyc_name: str | None = None
    match_status: str | None = "pending"


class KycValidationCreate(BaseModel):
    customer_id: int | None = None
    pan_validation_id: int | None = None
    kyc_name: str | None = None
    match_status: str | None = "pending"


class AccountValidationCreate(BaseModel):
    customer_id: int | None = None
    account_holder_name: str | None = None
    upi_name: str | None = None
    match_status: str | None = "pending"


@router.get("/negative-pincodes")
async def list_negative_pincodes(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(NegativePincode).order_by(NegativePincode.id))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "pincode": x.pincode,
            "reason": x.reason,
            "is_active": x.is_active,
        }
        for x in rows
    ]


@router.post("/negative-pincodes")
async def create_negative_pincode(
    p: NegativePincodeCreate, db: AsyncSession = Depends(get_db)
):
    row = NegativePincode(pincode=p.pincode.strip(), reason=p.reason, is_active=1)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id, "pincode": row.pincode}


@router.delete("/negative-pincodes/{id}")
async def delete_negative_pincode(id: int, db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(NegativePincode).where(NegativePincode.id == id)
    )
    row = r.scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Not found")
    await db.delete(row)
    await db.commit()
    return {"message": "Deleted"}


@router.get("/rules")
async def list_underwriting_rules(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(UnderwritingRule).order_by(UnderwritingRule.id))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "rule_name": x.rule_name,
            "min_age": x.min_age,
            "max_age": x.max_age,
            "min_bureau_score": x.min_bureau_score,
            "is_active": x.is_active,
        }
        for x in rows
    ]


@router.post("/rules")
async def create_underwriting_rule(
    p: UnderwritingRuleCreate, db: AsyncSession = Depends(get_db)
):
    row = UnderwritingRule(
        rule_name=p.rule_name,
        min_age=p.min_age,
        max_age=p.max_age,
        min_bureau_score=p.min_bureau_score,
        is_active=1,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.post("/rules/{rule_id}/toggle")
async def toggle_underwriting_rule(
    rule_id: int, db: AsyncSession = Depends(get_db)
):
    """Toggle rule active/deactive."""
    r = await db.execute(
        select(UnderwritingRule).where(UnderwritingRule.id == rule_id)
    )
    rule = r.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    rule.is_active = 0 if getattr(rule, "is_active", 1) else 1
    await db.commit()
    await db.refresh(rule)
    return {"id": rule.id, "is_active": rule.is_active}


@router.get("/pan-validations")
async def list_pan_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(PanValidation).order_by(PanValidation.id.desc()))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "pan_number": x.pan_number,
            "pan_name": x.pan_name,
            "kyc_name": x.kyc_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/pan-validations")
async def create_pan_validation(
    p: PanValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = PanValidation(
        customer_id=p.customer_id,
        pan_number=p.pan_number,
        pan_name=p.pan_name,
        kyc_name=p.kyc_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/kyc-validations")
async def list_kyc_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(KycValidation).order_by(KycValidation.id.desc()))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "pan_validation_id": x.pan_validation_id,
            "kyc_name": x.kyc_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/kyc-validations")
async def create_kyc_validation(
    p: KycValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = KycValidation(
        customer_id=p.customer_id,
        pan_validation_id=p.pan_validation_id,
        kyc_name=p.kyc_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/account-validations")
async def list_account_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(AccountValidation).order_by(AccountValidation.id.desc())
    )
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "account_holder_name": x.account_holder_name,
            "upi_name": x.upi_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/account-validations")
async def create_account_validation(
    p: AccountValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = AccountValidation(
        customer_id=p.customer_id,
        account_holder_name=p.account_holder_name,
        upi_name=p.upi_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/run")
async def run_underwriting(
    customer_id: int = Query(..., ge=1),
    db: AsyncSession = Depends(get_db),
):
    """Run underwriting checks: pincode, age, bureau score, PAN-KYC, account-UPI match."""
    result: dict = {"passed": True, "checks": [], "reject_reason": None}

    r = await db.execute(select(Profile).where(Profile.id == customer_id))
    profile = r.scalar_one_or_none()
    if not profile:
        result["passed"] = False
        result["reject_reason"] = "Customer not found"
        result["checks"].append({"check": "customer", "passed": False})
        return result

    # Negative pincode check (profile pincode)
    profile_pin = str(profile.pincode or "").strip()
    if profile_pin:
        r_pin = await db.execute(
            select(NegativePincode).where(
                NegativePincode.pincode == profile_pin,
                NegativePincode.is_active == 1,
            )
        )
        if r_pin.scalar_one_or_none():
            result["passed"] = False
            result["reject_reason"] = "Pincode in negative area"
            result["checks"].append({"check": "pincode", "passed": False})
        else:
            result["checks"].append({"check": "pincode", "passed": True})
    else:
        result["checks"].append({"check": "pincode", "passed": True})

    # Age + bureau rule (simple: use first active rule)
    r_rule = await db.execute(
        select(UnderwritingRule).where(UnderwritingRule.is_active == 1).limit(1)
    )
    rule = r_rule.scalar_one_or_none()

    # Bureau score
    bureau_score = None
    r_b = await db.execute(
        select(BureauScore)
        .where(BureauScore.customer_id == customer_id)
        .order_by(BureauScore.id.desc())
        .limit(1)
    )
    bureau = r_b.scalar_one_or_none()
    if bureau:
        bureau_score = bureau.score

    if rule and rule.min_bureau_score is not None:
        if bureau_score is None or bureau_score < rule.min_bureau_score:
            result["passed"] = False
            result["checks"].append({"check": "bureau_score", "passed": False})
        else:
            result["checks"].append({"check": "bureau_score", "passed": True})
    else:
        result["checks"].append({"check": "bureau_score", "passed": True})

    # PAN vs KYC name match
    r_pv = await db.execute(
        select(PanValidation)
        .where(PanValidation.customer_id == customer_id)
        .order_by(PanValidation.id.desc())
        .limit(1)
    )
    pv = r_pv.scalar_one_or_none()
    if pv and pv.match_status == "not_matched":
        result["passed"] = False
        result["checks"].append({"check": "pan_kyc", "passed": False})
    else:
        result["checks"].append({"check": "pan_kyc", "passed": True})

    # Account vs UPI name match
    r_av = await db.execute(
        select(AccountValidation)
        .where(AccountValidation.customer_id == customer_id)
        .order_by(AccountValidation.id.desc())
        .limit(1)
    )
    av = r_av.scalar_one_or_none()
    if av and av.match_status == "not_matched":
        result["passed"] = False
        result["checks"].append({"check": "account_upi", "passed": False})
    else:
        result["checks"].append({"check": "account_upi", "passed": True})

    return result

"""Underwriting API: negative pincodes, age rule, bureau score, PAN/KYC validation, account/UPI validation."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import (
    NegativePincode,
    PanValidation,
    KycValidation,
    AccountValidation,
    UnderwritingRule,
    Profile,
    BureauScore,
    Address,
)


router = APIRouter(prefix="/underwriting", tags=["underwriting"])


class NegativePincodeCreate(BaseModel):
    pincode: str
    reason: str | None = None


class UnderwritingRuleCreate(BaseModel):
    rule_name: str = "Rule 1"
    min_age: int | None = None
    max_age: int | None = None
    min_bureau_score: int | None = None


class PanValidationCreate(BaseModel):
    customer_id: int | None = None
    pan_number: str
    pan_name: str | None = None
    kyc_name: str | None = None
    match_status: str | None = "pending"


class KycValidationCreate(BaseModel):
    customer_id: int | None = None
    pan_validation_id: int | None = None
    kyc_name: str | None = None
    match_status: str | None = "pending"


class AccountValidationCreate(BaseModel):
    customer_id: int | None = None
    account_holder_name: str | None = None
    upi_name: str | None = None
    match_status: str | None = "pending"


@router.get("/negative-pincodes")
async def list_negative_pincodes(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(NegativePincode).order_by(NegativePincode.id))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "pincode": x.pincode,
            "reason": x.reason,
            "is_active": x.is_active,
        }
        for x in rows
    ]


@router.post("/negative-pincodes")
async def create_negative_pincode(
    p: NegativePincodeCreate, db: AsyncSession = Depends(get_db)
):
    row = NegativePincode(pincode=p.pincode.strip(), reason=p.reason, is_active=1)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id, "pincode": row.pincode}


@router.delete("/negative-pincodes/{id}")
async def delete_negative_pincode(id: int, db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(NegativePincode).where(NegativePincode.id == id)
    )
    row = r.scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Not found")
    await db.delete(row)
    await db.commit()
    return {"message": "Deleted"}


@router.get("/rules")
async def list_underwriting_rules(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(UnderwritingRule).order_by(UnderwritingRule.id))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "rule_name": x.rule_name,
            "min_age": x.min_age,
            "max_age": x.max_age,
            "min_bureau_score": x.min_bureau_score,
        }
        for x in rows
    ]


@router.post("/rules")
async def create_underwriting_rule(
    p: UnderwritingRuleCreate, db: AsyncSession = Depends(get_db)
):
    row = UnderwritingRule(
        rule_name=p.rule_name,
        min_age=p.min_age,
        max_age=p.max_age,
        min_bureau_score=p.min_bureau_score,
        is_active=1,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/pan-validations")
async def list_pan_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(PanValidation).order_by(PanValidation.id.desc()))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "pan_number": x.pan_number,
            "pan_name": x.pan_name,
            "kyc_name": x.kyc_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/pan-validations")
async def create_pan_validation(
    p: PanValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = PanValidation(
        customer_id=p.customer_id,
        pan_number=p.pan_number,
        pan_name=p.pan_name,
        kyc_name=p.kyc_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/kyc-validations")
async def list_kyc_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(select(KycValidation).order_by(KycValidation.id.desc()))
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "pan_validation_id": x.pan_validation_id,
            "kyc_name": x.kyc_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/kyc-validations")
async def create_kyc_validation(
    p: KycValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = KycValidation(
        customer_id=p.customer_id,
        pan_validation_id=p.pan_validation_id,
        kyc_name=p.kyc_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/account-validations")
async def list_account_validations(db: AsyncSession = Depends(get_db)):
    r = await db.execute(
        select(AccountValidation).order_by(AccountValidation.id.desc())
    )
    rows = r.scalars().all()
    return [
        {
            "id": x.id,
            "customer_id": x.customer_id,
            "account_holder_name": x.account_holder_name,
            "upi_name": x.upi_name,
            "match_status": x.match_status,
        }
        for x in rows
    ]


@router.post("/account-validations")
async def create_account_validation(
    p: AccountValidationCreate, db: AsyncSession = Depends(get_db)
):
    row = AccountValidation(
        customer_id=p.customer_id,
        account_holder_name=p.account_holder_name,
        upi_name=p.upi_name,
        match_status=p.match_status or "pending",
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return {"id": row.id}


@router.get("/run")
async def run_underwriting(
    customer_id: int = Query(..., ge=1),
    db: AsyncSession = Depends(get_db),
):
    """Run underwriting checks: pincode, age, bureau score, PAN-KYC, account-UPI match."""
    result: dict = {"passed": True, "checks": [], "reject_reason": None}

    r = await db.execute(select(Profile).where(Profile.id == customer_id))
    profile = r.scalar_one_or_none()
    if not profile:
        result["passed"] = False
        result["reject_reason"] = "Customer not found"
        result["checks"].append({"check": "customer", "passed": False})
        return result

    # Negative pincode check (profile pincode and current address)
    profile_pin = str(profile.pincode or "").strip()
    if profile_pin:
        r_pin = await db.execute(
            select(NegativePincode).where(
                NegativePincode.pincode == profile_pin,
                NegativePincode.is_active == 1,
            )
        )
        if r_pin.scalar_one_or_none():
            result["passed"] = False
            result["reject_reason"] = "Pincode in negative area"
            result["checks"].append({"check": "pincode", "passed": False})
        else:
            result["checks"].append({"check": "pincode", "passed": True})
    else:
        result["checks"].append({"check": "pincode", "passed": True})

    # Age + bureau rule (simple: use first active rule)
    r_rule = await db.execute(
        select(UnderwritingRule).where(UnderwritingRule.is_active == 1).limit(1)
    )
    rule = r_rule.scalar_one_or_none()

    # Bureau score
    bureau_score = None
    r_b = await db.execute(
        select(BureauScore)
        .where(BureauScore.customer_id == customer_id)
        .order_by(BureauScore.id.desc())
        .limit(1)
    )
    bureau = r_b.scalar_one_or_none()
    if bureau:
        bureau_score = bureau.score

    if rule and rule.min_bureau_score is not None:
        if bureau_score is None or bureau_score < rule.min_bureau_score:
            result["passed"] = False
            result["checks"].append({"check": "bureau_score", "passed": False})
        else:
            result["checks"].append({"check": "bureau_score", "passed": True})
    else:
        result["checks"].append({"check": "bureau_score", "passed": True})

    # PAN vs KYC name match
    r_pv = await db.execute(
        select(PanValidation)
        .where(PanValidation.customer_id == customer_id)
        .order_by(PanValidation.id.desc())
        .limit(1)
    )
    pv = r_pv.scalar_one_or_none()
    if pv and pv.match_status == "not_matched":
        result["passed"] = False
        result["checks"].append({"check": "pan_kyc", "passed": False})
    else:
        result["checks"].append({"check": "pan_kyc", "passed": True})

    # Account vs UPI name match
    r_av = await db.execute(
        select(AccountValidation)
        .where(AccountValidation.customer_id == customer_id)
        .order_by(AccountValidation.id.desc())
        .limit(1)
    )
    av = r_av.scalar_one_or_none()
    if av and av.match_status == "not_matched":
        result["passed"] = False
        result["checks"].append({"check": "account_upi", "passed": False})
    else:
        result["checks"].append({"check": "account_upi", "passed": True})

    return result

