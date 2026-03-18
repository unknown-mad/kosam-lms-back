"""Product CRUD API - list, create, and update products."""
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import Product, ProductBureauFeeBucket, ProductLoanTenureBucket, ProductUiConfig
from ..auth import get_current_user

router = APIRouter(
    prefix="/products",
    tags=["products"],
    dependencies=[Depends(get_current_user)],
)


class LoanTenureBucketInput(BaseModel):
    minAmount: int
    maxAmount: int
    tenureInDays: int


class BureauFeeBucketInput(BaseModel):
    minScore: int
    maxScore: int
    processFee: float
    interestRate: float | None = None


class ProductCreate(BaseModel):
    id: int | None = None
    productName: str | None = None
    product_type: str | None = None
    interestRate: float | None = None
    interestRateType: int | None = None
    processFee: float | None = None
    bureauFeeBuckets: list[BureauFeeBucketInput] | None = None
    loanTenureBuckets: list[LoanTenureBucketInput] | None = None
    tenureInDays: int | None = None
    numberOfEmi: int | None = None
    platformCharge: float | None = 0
    collectionCharge: float | None = 0
    convienceCharge: float | None = 0
    firstLoanAmount: int | None = 5000
    incrementPerCycle: int | None = 5000
    maxLoanAmount: int | None = None


def _to_response(p: Product, buckets: list | None = None, tenure_buckets: list | None = None) -> dict:
    return {
        "id": p.id,
        "productName": p.product_name,
        "productType": p.product_type or "Active",
        "createdDate": p.created_at.isoformat() if p.created_at else None,
        "updatedDate": p.updated_at.isoformat() if p.updated_at else None,
        "interestRate": p.interest_rate,
        "interestRateType": p.interest_rate_type or 1,
        "processFee": p.process_fee,
        "tenureInDays": p.tenure_in_days,
        "numberOfEmi": p.number_of_emi,
        "platformCharge": p.platform_charge or 0,
        "collectionCharge": p.collection_charge or 0,
        "convienceCharge": p.convience_charge or 0,
        "firstLoanAmount": p.first_loan_amount or 5000,
        "incrementPerCycle": p.increment_per_cycle or 5000,
        "maxLoanAmount": p.max_loan_amount,
        "bureauFeeBuckets": buckets if buckets is not None else [],
        "loanTenureBuckets": tenure_buckets if tenure_buckets is not None else [],
    }


async def _get_buckets_for_product(db: AsyncSession, product_id: int) -> list:
    r = await db.execute(
        select(ProductBureauFeeBucket)
        .where(ProductBureauFeeBucket.product_id == product_id)
        .order_by(ProductBureauFeeBucket.min_bureau_score.desc())
    )
    buckets = r.scalars().all()
    return [
        {"minScore": b.min_bureau_score, "maxScore": b.max_bureau_score, "processFee": b.process_fee, "interestRate": getattr(b, "interest_rate", None)}
        for b in buckets
    ]


async def _get_tenure_buckets_for_product(db: AsyncSession, product_id: int) -> list:
    r = await db.execute(
        select(ProductLoanTenureBucket)
        .where(ProductLoanTenureBucket.product_id == product_id)
        .order_by(ProductLoanTenureBucket.min_loan_amount.asc())
    )
    buckets = r.scalars().all()
    return [
        {"minAmount": b.min_loan_amount, "maxAmount": b.max_loan_amount, "tenureInDays": b.tenure_in_days}
        for b in buckets
    ]


@router.get("/details")
async def list_products(db: AsyncSession = Depends(get_db)):
    """List all products with bureau fee buckets."""
    result = await db.execute(select(Product).order_by(Product.id))
    products = result.scalars().all()
    out = []
    for p in products:
        buckets = await _get_buckets_for_product(db, p.id)
        tenure_buckets = await _get_tenure_buckets_for_product(db, p.id)
        out.append(_to_response(p, buckets, tenure_buckets))
    return out


@router.get("/{product_id}")
async def get_product_details(
    product_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete product configuration for View modal / detail page.

    Combines:
    - Core product fields
    - Bureau fee buckets
    - Loan tenure buckets
    - Latest UI snapshot from ProductUiConfig (if present)
    """
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail=f"Product id {product_id} not found")

    buckets = await _get_buckets_for_product(db, product.id)
    tenure_buckets = await _get_tenure_buckets_for_product(db, product.id)

    cfg_result = await db.execute(
        select(ProductUiConfig).where(ProductUiConfig.product_id == product.id)
    )
    cfg = cfg_result.scalar_one_or_none()

    ui_config: dict | None = None
    if cfg:
        ui_config = {
            "productName": cfg.product_name,
            "interestRate": cfg.interest_rate,
            "processFee": cfg.process_fee,
            "platformCharge": cfg.platform_charge,
            "collectionCharge": cfg.collection_charge,
            "convienceCharge": cfg.convience_charge,
            "firstLoanAmount": cfg.first_loan_amount,
            "incrementPerCycle": cfg.increment_per_cycle,
            "maxLoanAmount": cfg.max_loan_amount,
            "bureauFeeBuckets": json.loads(cfg.bureau_fee_buckets_json)
            if cfg.bureau_fee_buckets_json
            else [],
            "loanTenureBuckets": json.loads(cfg.loan_tenure_buckets_json)
            if cfg.loan_tenure_buckets_json
            else [],
        }

    return {
        **_to_response(product, buckets, tenure_buckets),
        "uiConfig": ui_config,
    }


@router.post("/create")
async def create_or_update_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new product or update existing (if id provided)."""
    if payload.id:
        # Update existing
        result = await db.execute(select(Product).where(Product.id == payload.id))
        product = result.scalar_one_or_none()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product id {payload.id} not found")
        if payload.interestRate is not None:
            product.interest_rate = payload.interestRate
        if payload.processFee is not None:
            product.process_fee = payload.processFee
        if payload.tenureInDays is not None:
            product.tenure_in_days = payload.tenureInDays
        if payload.numberOfEmi is not None:
            product.number_of_emi = payload.numberOfEmi
        if payload.platformCharge is not None:
            product.platform_charge = payload.platformCharge
        if payload.collectionCharge is not None:
            product.collection_charge = payload.collectionCharge
        if payload.convienceCharge is not None:
            product.convience_charge = payload.convienceCharge
        if payload.productName is not None:
            product.product_name = payload.productName
        if payload.product_type is not None:
            product.product_type = payload.product_type
        if payload.interestRateType is not None:
            product.interest_rate_type = payload.interestRateType
        if payload.firstLoanAmount is not None:
            product.first_loan_amount = payload.firstLoanAmount
        if payload.incrementPerCycle is not None:
            product.increment_per_cycle = payload.incrementPerCycle
        if payload.maxLoanAmount is not None:
            product.max_loan_amount = payload.maxLoanAmount
        if payload.bureauFeeBuckets is not None:
            await db.execute(delete(ProductBureauFeeBucket).where(ProductBureauFeeBucket.product_id == product.id))
            for b in payload.bureauFeeBuckets:
                db.add(ProductBureauFeeBucket(
                    product_id=product.id,
                    min_bureau_score=b.minScore,
                    max_bureau_score=b.maxScore,
                    process_fee=b.processFee,
                    interest_rate=b.interestRate,
                ))
        if payload.loanTenureBuckets is not None:
            await db.execute(delete(ProductLoanTenureBucket).where(ProductLoanTenureBucket.product_id == product.id))
            for t in payload.loanTenureBuckets:
                db.add(ProductLoanTenureBucket(
                    product_id=product.id,
                    min_loan_amount=t.minAmount,
                    max_loan_amount=t.maxAmount,
                    tenure_in_days=t.tenureInDays,
                ))
    else:
        # Create new
        product = Product(
            product_name=payload.productName or "New Product",
            product_type=payload.product_type or "Active",
            interest_rate=payload.interestRate,
            interest_rate_type=payload.interestRateType or 1,
            process_fee=payload.processFee,
            tenure_in_days=payload.tenureInDays,
            number_of_emi=payload.numberOfEmi,
            platform_charge=payload.platformCharge or 0,
            collection_charge=payload.collectionCharge or 0,
            convience_charge=payload.convienceCharge or 0,
            first_loan_amount=payload.firstLoanAmount or 5000,
            increment_per_cycle=payload.incrementPerCycle or 5000,
            max_loan_amount=payload.maxLoanAmount,
        )
        db.add(product)
        await db.flush()
        if payload.bureauFeeBuckets:
            for b in payload.bureauFeeBuckets:
                db.add(ProductBureauFeeBucket(
                    product_id=product.id,
                    min_bureau_score=b.minScore,
                    max_bureau_score=b.maxScore,
                    process_fee=b.processFee,
                    interest_rate=b.interestRate,
                ))
        if payload.loanTenureBuckets:
            for t in payload.loanTenureBuckets:
                db.add(ProductLoanTenureBucket(
                    product_id=product.id,
                    min_loan_amount=t.minAmount,
                    max_loan_amount=t.maxAmount,
                    tenure_in_days=t.tenureInDays,
                ))

    # Upsert into ProductUiConfig snapshot table
    # Single row per product_id capturing latest UI payload.
    cfg_result = await db.execute(
        select(ProductUiConfig).where(ProductUiConfig.product_id == product.id)
    )
    cfg = cfg_result.scalar_one_or_none()
    cfg_payload = {
        "product_name": product.product_name,
        "interest_rate": product.interest_rate,
        "process_fee": product.process_fee,
        "platform_charge": product.platform_charge,
        "collection_charge": product.collection_charge,
        "convience_charge": product.convience_charge,
        "first_loan_amount": product.first_loan_amount,
        "increment_per_cycle": product.increment_per_cycle,
        "max_loan_amount": product.max_loan_amount,
        "bureau_fee_buckets_json": json.dumps(
            [b.model_dump() for b in (payload.bureauFeeBuckets or [])]
        ) if payload.bureauFeeBuckets else None,
        "loan_tenure_buckets_json": json.dumps(
            [t.model_dump() for t in (payload.loanTenureBuckets or [])]
        ) if payload.loanTenureBuckets else None,
    }
    if cfg:
        for k, v in cfg_payload.items():
            setattr(cfg, k, v)
    else:
        cfg = ProductUiConfig(
            product_id=product.id,
            **cfg_payload,
        )
        db.add(cfg)

    await db.commit()
    await db.refresh(product)
    buckets = await _get_buckets_for_product(db, product.id)
    tenure_buckets = await _get_tenure_buckets_for_product(db, product.id)
    return {"message": "Product saved successfully", "id": product.id, **_to_response(product, buckets, tenure_buckets)}


@router.get("/process-fee")
async def get_process_fee_by_bureau(
    product_id: int = Query(...),
    bureau_score: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get applicable processing fee (%) for a product given customer bureau score."""
    r = await db.execute(
        select(ProductBureauFeeBucket)
        .where(
            ProductBureauFeeBucket.product_id == product_id,
            ProductBureauFeeBucket.min_bureau_score <= bureau_score,
            ProductBureauFeeBucket.max_bureau_score >= bureau_score,
        )
        .order_by(ProductBureauFeeBucket.min_bureau_score.desc())
        .limit(1)
    )
    bucket = r.scalar_one_or_none()
    if bucket:
        return {"processFee": bucket.process_fee, "source": "bureau_bucket"}
    # Fallback to product default
    pr = await db.execute(select(Product).where(Product.id == product_id))
    product = pr.scalar_one_or_none()
    if product:
        return {"processFee": product.process_fee, "source": "product_default"}
    raise HTTPException(status_code=404, detail="Product not found")


@router.get("/interest-rate")
async def get_interest_by_bureau(
    product_id: int = Query(...),
    bureau_score: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get applicable interest rate (%) for a product given customer bureau score."""
    r = await db.execute(
        select(ProductBureauFeeBucket)
        .where(
            ProductBureauFeeBucket.product_id == product_id,
            ProductBureauFeeBucket.min_bureau_score <= bureau_score,
            ProductBureauFeeBucket.max_bureau_score >= bureau_score,
        )
        .order_by(ProductBureauFeeBucket.min_bureau_score.desc())
        .limit(1)
    )
    bucket = r.scalar_one_or_none()
    if bucket and getattr(bucket, "interest_rate", None) is not None:
        return {"interestRate": bucket.interest_rate, "source": "bureau_bucket"}
    pr = await db.execute(select(Product).where(Product.id == product_id))
    product = pr.scalar_one_or_none()
    if product and product.interest_rate is not None:
        return {"interestRate": product.interest_rate, "source": "product_default"}
    raise HTTPException(status_code=404, detail="Interest rate not configured")


@router.get("/tenure")
async def get_tenure_by_loan_amount(
    product_id: int = Query(...),
    loan_amount: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get applicable tenure (days) for a product given loan amount."""
    r = await db.execute(
        select(ProductLoanTenureBucket)
        .where(
            ProductLoanTenureBucket.product_id == product_id,
            ProductLoanTenureBucket.min_loan_amount <= loan_amount,
            ProductLoanTenureBucket.max_loan_amount >= loan_amount,
        )
        .order_by(ProductLoanTenureBucket.min_loan_amount.asc())
        .limit(1)
    )
    bucket = r.scalar_one_or_none()
    if bucket:
        return {"tenureInDays": bucket.tenure_in_days, "source": "amount_bucket"}
    pr = await db.execute(select(Product).where(Product.id == product_id))
    product = pr.scalar_one_or_none()
    if product and product.tenure_in_days is not None:
        return {"tenureInDays": product.tenure_in_days, "source": "product_default"}
    raise HTTPException(status_code=404, detail="Tenure not configured")
