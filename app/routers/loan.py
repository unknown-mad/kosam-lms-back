from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import Loan, RepaymentSchedule
from ..auth import get_current_user


router = APIRouter(
    prefix="/loans",
    tags=["loans"],
    dependencies=[Depends(get_current_user)],
)


class LoanStatusUpdate(BaseModel):
    loanId: int
    status: str


async def _repayment_schedule_exists(db: AsyncSession, loan_id: int) -> bool:
    result = await db.execute(
        select(RepaymentSchedule.id).where(RepaymentSchedule.loan_id == loan_id).limit(1)
    )
    return result.scalar_one_or_none() is not None


async def _generate_repayment_schedule(db: AsyncSession, loan: Loan) -> None:
    """Generate installment schedule rows for a loan based on EMI configuration."""
    if not loan.emi_amount or not loan.emi_count:
        raise HTTPException(status_code=400, detail="Loan EMI configuration (emi_amount/emi_count) is missing")

    if await _repayment_schedule_exists(db, loan.id):
        return

    base_date = loan.disbursed_at or datetime.utcnow()
    last_due_date = None

    principal_component = None
    interest_component = None
    if loan.approved_amount and loan.emi_count:
        principal_component = round(float(loan.approved_amount) / float(loan.emi_count), 2)
        interest_component = float(loan.emi_amount) - principal_component

    for installment_no in range(1, (loan.emi_count or 0) + 1):
        if loan.repayment_type == 1:  # Daily
            delta_days = installment_no
        elif loan.repayment_type == 2:  # Weekly
            delta_days = 7 * installment_no
        elif loan.repayment_type == 3:  # Monthly (approximate as 30 days)
            delta_days = 30 * installment_no
        elif loan.repayment_type == 4:  # Bullet - only final installment
            if installment_no != loan.emi_count:
                continue
            delta_days = loan.tenure_in_days or (30 * loan.emi_count)
        else:
            # Fallback to monthly style if repayment_type not set
            delta_days = 30 * installment_no

        due_date = base_date + timedelta(days=delta_days)
        last_due_date = due_date

        schedule = RepaymentSchedule(
            loan_id=loan.id,
            installment_no=installment_no,
            due_date=due_date,
            per_emi_principal=principal_component,
            per_emi_interest=interest_component,
            per_emi_collection=None,
            per_emi_platform=None,
            per_emi_convience=None,
            outstanding_amount=None,
            outstanding_principal=None,
            outstanding_interest=None,
            outstanding_collection=None,
            outstanding_platform=None,
            outstanding_convience=None,
            repayment_type=loan.repayment_type,
            repayment_amount=loan.emi_amount or 0.0,
            status="pending",
        )
        db.add(schedule)

    if last_due_date is not None:
        loan.tenure_end_date = last_due_date


@router.post("/update-status")
async def update_loan_status(payload: LoanStatusUpdate, db: AsyncSession = Depends(get_db)):
    """Update loan status. When status becomes 'disbursed', auto-create repayment schedule."""
    result = await db.execute(select(Loan).where(Loan.id == payload.loanId))
    loan = result.scalar_one_or_none()
    if not loan:
        raise HTTPException(status_code=404, detail=f"Loan id {payload.loanId} not found")

    previous_status = (loan.status or "").lower()
    new_status = payload.status.lower()

    loan.status = payload.status

    if new_status == "disbursed" and previous_status != "disbursed":
        if loan.disbursed_at is None:
            loan.disbursed_at = datetime.utcnow()
        await _generate_repayment_schedule(db, loan)

    await db.commit()
    await db.refresh(loan)

    return {"message": "Loan status updated", "loanId": loan.id, "status": loan.status}

