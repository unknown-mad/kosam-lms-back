"""Customer list API - returns Profile table data (customer_id, full_name, phone_number, status)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..auth import get_current_user
from ..model import (
    Profile,
    BureauScore,
    Address,
    Reference,
    EmploymentDetail,
    Account,
    Approval,
    UserJourneyStatus,
    Permission,
)

router = APIRouter(
    prefix="/customer",
    tags=["customer"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/get_by_customerId")
async def get_customer_list(
    page: int = Query(0, ge=0, description="Page (0-based)"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    customer_id: int | None = Query(None, description="Filter by customer ID"),
    pan_number: str | None = Query(None, description="Filter by PAN"),
    phone_number: str | None = Query(None, description="Filter by phone"),
    status: int | None = Query(None, description="1=Pending, 3=Approved, 4=Reject"),
    db: AsyncSession = Depends(get_db),
):
    """
    Customer list from Profile table.
    Returns: customer_id, full_name, phone_number, customer_status_id, created_date, pan_number, dob, pin_code.
    """
    q = select(Profile).order_by(Profile.id.desc())
    if customer_id is not None:
        q = q.where(Profile.id == customer_id)
    if pan_number:
        q = q.where(Profile.pan.ilike(f"%{pan_number}%"))
    if phone_number:
        q = q.where(Profile.user_mobile.ilike(f"%{phone_number}%"))
    offset = page * size
    if status is not None:
        # Status filter: fetch more, filter in memory, then paginate
        fetch_limit = offset + size + 500
        q = q.limit(fetch_limit)
    else:
        q = q.offset(offset).limit(size)

    result = await db.execute(q)
    profiles = result.scalars().all()

    rows = []
    for p in profiles:
        # Get latest bureau approved for status (1=Pending, 3=Approved, 4=Reject)
        bureau_result = await db.execute(
            select(BureauScore.approved)
            .where(BureauScore.customer_id == p.id)
            .order_by(BureauScore.id.desc())
            .limit(1)
        )
        approved = bureau_result.scalar_one_or_none()
        if approved is None:
            cust_status = 1  # Pending
        elif approved == 1:
            cust_status = 3  # Approved
        else:
            cust_status = 4  # Reject

        if status is not None and cust_status != status:
            continue

        rows.append({
            "customer_id": p.id,
            "full_name": p.full_name or "",
            "phone_number": p.user_mobile or "",
            "customer_status_id": cust_status,
            "created_date": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else "",
            "pan_number": p.pan or "",
            "dob": p.date_of_birth or "",
            "pin_code": p.pincode or "",
            "status": {1: "Pending", 3: "Approved", 4: "Reject"}.get(cust_status, "Pending"),
        })

    # Paginate after status filter (offset applied for filtered rows)
    if status is not None:
        return rows[offset:offset + size]
    return rows


@router.get("/summary")
async def get_customer_summary(
    page: int = Query(0, ge=0, description="Page (0-based)"),
    size: int = Query(10, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
):
    """
    Lightweight customer summary for dashboard/table view.

    Columns:
    - sr_no: running serial number within the page
    - customer_id: Profile.id
    - borrower: Profile.full_name
    - phone_number: Profile.user_mobile
    - status: derived from latest BureauScore.approved (Pending/Approved/Reject)
    - registration_date: Profile.created_at (ISO string)
    - action: latest UserJourneyStatus.current_step for that customer (if any)
    """
    offset = page * size
    q = (
        select(Profile)
        .order_by(Profile.id.desc())
        .offset(offset)
        .limit(size)
    )

    result = await db.execute(q)
    profiles = result.scalars().all()

    rows: list[dict] = []
    for idx, p in enumerate(profiles, start=1 + offset):
        # Derive customer status from latest bureau score (same logic as get_customer_list)
        bureau_result = await db.execute(
            select(BureauScore.approved)
            .where(BureauScore.customer_id == p.id)
            .order_by(BureauScore.id.desc())
            .limit(1)
        )
        approved = bureau_result.scalar_one_or_none()
        if approved is None:
            cust_status = 1  # Pending
        elif approved == 1:
            cust_status = 3  # Approved
        else:
            cust_status = 4  # Reject
        status_label = {1: "Pending", 3: "Approved", 4: "Reject"}.get(cust_status, "Pending")

        # Latest journey step as "Action"
        journey_result = await db.execute(
            select(UserJourneyStatus.current_step)
            .where(UserJourneyStatus.customer_id == p.id)
            .order_by(UserJourneyStatus.id.desc())
            .limit(1)
        )
        current_step = journey_result.scalar_one_or_none() or ""

        rows.append(
            {
                "sr_no": idx,
                "customer_id": p.id,
                "borrower": p.full_name or "",
                "phone_number": p.user_mobile or "",
                "status": status_label,
                "registration_date": p.created_at.isoformat() if p.created_at else "",
                "action": current_step,
            }
        )

    return rows


@router.get("/permissions")
async def get_customer_permissions(
    customer_id: int = Query(..., description="Customer ID from profiles.id"),
    db: AsyncSession = Depends(get_db),
):
    """
    Return app permission flags for a customer, based on the journey.

    Looks up the Profile by customer_id, then:
    - First tries Profile.permission_id -> Permission row
    - If missing, falls back to latest Permission by user_mobile

    Response example:
    {
      "customer_id": 123,
      "user_mobile": "98xxxxxx",
      "permissions": {
        "camera": 1,
        "sms": 1,
        "storage": 0,
        "location": 1,
        "completed": 1
      }
    }
    """
    # Get profile
    profile_result = await db.execute(
        select(Profile).where(Profile.id == customer_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")

    perm_row: Permission | None = None

    # Prefer explicit foreign key if present
    if getattr(profile, "permission_id", None):
        perm_result = await db.execute(
            select(Permission).where(Permission.id == profile.permission_id)
        )
        perm_row = perm_result.scalar_one_or_none()

    # Fallback: latest permission by user_mobile
    if not perm_row and profile.user_mobile:
        perm_result = await db.execute(
            select(Permission)
            .where(Permission.user_mobile == profile.user_mobile)
            .order_by(Permission.id.desc())
            .limit(1)
        )
        perm_row = perm_result.scalar_one_or_none()

    perms = {
        "camera": int(perm_row.camera) if perm_row and perm_row.camera is not None else 0,
        "sms": int(perm_row.sms) if perm_row and perm_row.sms is not None else 0,
        "storage": int(perm_row.storage) if perm_row and perm_row.storage is not None else 0,
        "location": int(perm_row.location) if perm_row and perm_row.location is not None else 0,
        "completed": int(perm_row.completed) if perm_row and perm_row.completed is not None else 0,
    }

    return {
        "customer_id": profile.id,
        "user_mobile": profile.user_mobile or "",
        "permissions": perms,
    }


@router.get("/full_details")
async def get_customer_full_details(
    customer_id: int = Query(..., description="Customer ID"),
    db: AsyncSession = Depends(get_db),
):
    """
    Returns full customer profile data for the LMS frontend:
    customerDetails, addressList, referenceList, employmentDetails, loanList, bankList, statuses.
    """
    # Profile
    profile_result = await db.execute(select(Profile).where(Profile.id == customer_id))
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")

    # Bureau status
    bureau_result = await db.execute(
        select(BureauScore.approved)
        .where(BureauScore.customer_id == customer_id)
        .order_by(BureauScore.id.desc())
        .limit(1)
    )
    approved = bureau_result.scalar_one_or_none()
    if approved is None:
        customer_status = 1
    elif approved == 1:
        customer_status = 3
    else:
        customer_status = 4

    # Addresses
    addr_result = await db.execute(
        select(Address).where(Address.customer_id == customer_id).order_by(Address.id)
    )
    addresses = addr_result.scalars().all()
    address_list = []
    for a in addresses:
        addr_type = a.address_type
        if isinstance(addr_type, str):
            addr_type = 1 if addr_type.lower() == "current" else (2 if addr_type.lower() == "permanent" else addr_type)
        full_addr = (a.address_line1 or "").strip()
        if a.address_line2:
            full_addr = (full_addr + " " + (a.address_line2 or "").strip()).strip()
        address_list.append({
            "address_type": addr_type,
            "full_address": full_addr,
            "address_line1": a.address_line1 or "",
            "address_line2": a.address_line2 or "",
            "land_mark": a.address_line2 or "",
            "city": a.city or "",
            "state": a.state or "",
            "pin_code": a.pincode or "",
            "pincode": a.pincode or "",
        })

    # References
    ref_result = await db.execute(
        select(Reference).where(Reference.customer_id == customer_id).order_by(Reference.id)
    )
    refs = ref_result.scalars().all()
    reference_list = [
        {
            "reference_type_name": r.name or "",
            "full_name": r.name or "",
            "phone_number": r.mobile or "",
            "relationship": r.relation or "",
        }
        for r in refs
    ]

    # Employment
    emp_result = await db.execute(
        select(EmploymentDetail).where(EmploymentDetail.customer_id == customer_id).order_by(EmploymentDetail.id.desc()).limit(1)
    )
    emp = emp_result.scalar_one_or_none()
    employment_details = {}
    if emp:
        employment_details = {
            "company_name": emp.employer_name or "",
            "hr_contact_number": "",
            "monthly_income": str(emp.monthly_income) if emp.monthly_income is not None else "",
            "company_address": emp.office_address or "",
            "office_landmark": "",
            "office_city_name": "",
            "office_state_name": "",
            "office_pin_code": "",
        }

    # Loans (from Approvals)
    loan_result = await db.execute(
        select(Approval).where(Approval.customer_id == customer_id).order_by(Approval.id.desc())
    )
    approvals = loan_result.scalars().all()
    loan_list = [
        {
            "loan_id": a.id,
            "lender_name": a.lender_name or "",
            "loan_amount": a.loan_amount or 0,
            "tenure_months": a.tenure_months or 0,
            "interest_rate": a.interest_rate or 0,
            "emi": a.emi or 0,
            "status": a.status or "",
        }
        for a in approvals
    ]

    # Bank accounts
    acc_result = await db.execute(
        select(Account).where(Account.customer_id == customer_id).order_by(Account.id)
    )
    accounts = acc_result.scalars().all()
    bank_list = [
        {
            "bank_name": a.bank_name or "",
            "account_number": a.account_number_masked or "",
            "ifsc_code": "",
            "upi_id": a.upi_id or "",
        }
        for a in accounts
    ]

    customer_details = {
        "customer_id": profile.id,
        "full_name": profile.full_name or "",
        "father_name": profile.father_name or "",
        "phone_number": profile.user_mobile or "",
        "user_mobile": profile.user_mobile or "",
        "dob": profile.date_of_birth or "",
        "date_of_birth": profile.date_of_birth or "",
        "pan_number": profile.pan or "",
        "pan": profile.pan or "",
        "aadhaar_number": "",
        "email": "",
        "gender": "",
        "occupation": profile.employment_type or "",
        "employment_type": profile.employment_type or "",
        "pincode": profile.pincode or "",
    }

    return {
        "customerDetails": customer_details,
        "addressList": address_list,
        "referenceList": reference_list,
        "employmentDetails": employment_details,
        "loanList": loan_list,
        "bankList": bank_list,
        "statuses": {
            "customerStatus": customer_status,
            "loanStatus": 0,
            "disbursalStatus": 0,
        },
    }
