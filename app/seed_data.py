"""Seed dummy data into all kosam_uat tables. Run: python -m app.seed_data"""
import asyncio
import hashlib
import secrets
from app.database import async_session, engine
from app.model import (
    Base, Contact, OTP, Token, Permission, Profile, Lender, LenderAssignment,
    BureauScore, Address, Reference, EmploymentDetail, Selfie, Account, Approval,
    LmsUser, UserJourneyStatus, Product, ProductBureauFeeBucket,
)
from sqlalchemy import text


def _hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


async def seed():
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS kosam_uat"))
        await conn.run_sync(Base.metadata.create_all)
        # Reset sequences so new inserts get correct IDs (avoids conflict with existing data)
        for tbl in ["approvals", "accounts", "selfies", "employment_details", "references", "addresses",
                    "lender_assignments", "bureau_scores", "lenders", "contacts", "otps", "tokens",
                    "profiles", "permissions", "user_journey_status", "products", "product_bureau_fee_buckets", "product_loan_tenure_buckets"]:
            try:
                await conn.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('kosam_uat.{tbl}','id'), "
                    f"COALESCE((SELECT MAX(id) FROM kosam_uat.{tbl}), 0))"
                ))
            except Exception:
                pass

    async with async_session() as db:
        try:
            # 1. Permission (no FK)
            seed_mobile = f"98{secrets.token_hex(4)}"[:10]
            perm = Permission(
                user_mobile=seed_mobile,
                camera=1, sms=1, storage=1, location=1, completed=1,
            )
            db.add(perm)
            await db.flush()

            # 2. Profile (FK permission) - use unique dummy PANs and mobiles
            sfx = secrets.token_hex(2).upper()
            m1, m2, m3 = seed_mobile, f"98{secrets.token_hex(4)}"[:10], f"98{secrets.token_hex(4)}"[:10]
            profiles = [
                Profile(
                    permission_id=perm.id,
                    full_name="Rajesh Kumar",
                    pan=f"DUMMY{sfx}01A",
                    date_of_birth="15/05/1990",
                    father_name="Suresh Kumar",
                    pincode="110001",
                    employment_type="Salaried",
                    loan_purpose="Personal",
                    user_mobile=m1,
                ),
                Profile(
                    permission_id=perm.id,
                    full_name="Priya Sharma",
                    pan=f"DUMMY{sfx}02B",
                    date_of_birth="22/08/1992",
                    father_name="Ramesh Sharma",
                    pincode="400001",
                    employment_type="Self-Employed",
                    loan_purpose="Business",
                    user_mobile=m2,
                ),
                Profile(
                    permission_id=perm.id,
                    full_name="Amit Patel",
                    pan=f"DUMMY{sfx}03C",
                    date_of_birth="10/12/1988",
                    father_name="Vijay Patel",
                    pincode="380001",
                    employment_type="Salaried",
                    loan_purpose="Education",
                    user_mobile=m3,
                ),
            ]
            for p in profiles:
                db.add(p)
            await db.flush()

            # 3. Contact (no FK) - unique email
            suffix = secrets.token_hex(3)
            for i, (nm, em) in enumerate([("John Doe", f"john{suffix}@test.com"), ("Jane Smith", f"jane{suffix}@test.com")]):
                db.add(Contact(name=nm, email=em, phone=f"99999{i}0000"))
            await db.flush()

            # 4. OTP, Token
            db.add(OTP(mobile=seed_mobile, otp="123456", used=0))
            db.add(Token(token=f"dummy-{secrets.token_hex(8)}", mobile=seed_mobile))
            await db.flush()

            # 5. Lender (no FK)
            lenders = [
                Lender(lender_name="Bank A", roi_min=10, roi_max=18, processing_fee_min=1000, processing_fee_max=5000,
                       loan_amount_min=10000, loan_amount_max=500000, tenure_min=12, tenure_max=60),
                Lender(lender_name="NBFC B", roi_min=12, roi_max=24, processing_fee_min=500, processing_fee_max=3000,
                       loan_amount_min=5000, loan_amount_max=200000, tenure_min=6, tenure_max=36),
            ]
            for l in lenders:
                db.add(l)
            await db.flush()

            # 6. LmsUser (no FK) - skip if exists
            from sqlalchemy import select
            r = await db.execute(select(LmsUser).where(LmsUser.user_name == "admin"))
            if not r.scalar_one_or_none():
                db.add(LmsUser(user_name="admin", password_hash=_hash_password("admin123"), name="Admin", status="active"))
            await db.flush()

            # 7. BureauScore (FK Profile)
            for p in profiles:
                db.add(BureauScore(user_mobile=p.user_mobile, customer_id=p.id, score=750, approved=1))
            await db.flush()

            # 8. LenderAssignment (FK Profile, Lender)
            db.add(LenderAssignment(user_mobile=profiles[0].user_mobile, customer_id=profiles[0].id, lender_id=lenders[0].id,
                                   name="Rajesh Kumar", lender_name="Bank A", status="accepted"))
            await db.flush()

            # 9. Address (FK Profile)
            for p in profiles:
                db.add(Address(customer_id=p.id, user_mobile=p.user_mobile, address_line1="123 Main St",
                              city="Mumbai", state="Maharashtra", pincode=p.pincode))
            await db.flush()

            # 10. Reference (FK Profile)
            for p in profiles:
                db.add(Reference(customer_id=p.id, user_mobile=p.user_mobile, name="Ref " + p.full_name.split()[0], relation="Friend", mobile="9999999999"))
            await db.flush()

            # 11. EmploymentDetail (FK Profile)
            for p in profiles:
                db.add(EmploymentDetail(customer_id=p.id, user_mobile=p.user_mobile, employer_name="ABC Corp",
                                       designation="Engineer", monthly_income=50000.0, employment_type=p.employment_type))
            await db.flush()

            # 12. Selfie (FK Profile)
            for p in profiles:
                db.add(Selfie(customer_id=p.id, user_mobile=p.user_mobile, selfie_url="https://example.com/selfie.jpg", verified=1))
            await db.flush()

            # 13. Account (FK Profile)
            for p in profiles:
                db.add(Account(customer_id=p.id, user_mobile=p.user_mobile, bank_name="HDFC", account_number_masked="****1234", status="verified"))
            await db.flush()

            # 14. Approval (FK Profile)
            for p in profiles:
                db.add(Approval(customer_id=p.id, user_mobile=p.user_mobile, lender_name="Bank A", loan_amount=100000,
                               tenure_months=24, interest_rate=12.5, emi=4727.0, status="approved"))
            await db.flush()

            # 15. UserJourneyStatus (FK Profile)
            for p in profiles:
                db.add(UserJourneyStatus(user_mobile=p.user_mobile, customer_id=p.id, current_step="completed",
                                        permissions_completed=1, profile_completed=1, bureau_completed=1))
            await db.flush()

            # 16. Product (dummy products - loan amount: 1st cycle 5000, +5000 per cycle, managed from LMS)
            products = [
                Product(product_name="Personal Loan", product_type="Active",
                        interest_rate=12.5, process_fee=2.0, tenure_in_days=365, number_of_emi=12,
                        platform_charge=1.0, collection_charge=0.5, convience_charge=0.5,
                        first_loan_amount=5000, increment_per_cycle=5000, max_loan_amount=50000),
                Product(product_name="Business Loan", product_type="Active",
                        interest_rate=14.0, process_fee=2.5, tenure_in_days=730, number_of_emi=24,
                        platform_charge=1.5, collection_charge=0.5, convience_charge=0.5,
                        first_loan_amount=10000, increment_per_cycle=5000, max_loan_amount=100000),
                Product(product_name="Education Loan", product_type="Active",
                        interest_rate=10.0, process_fee=1.5, tenure_in_days=1095, number_of_emi=36,
                        platform_charge=0.5, collection_charge=0.0, convience_charge=0.0,
                        first_loan_amount=5000, increment_per_cycle=5000, max_loan_amount=None),
            ]
            for pr in products:
                db.add(pr)
            await db.flush()

            await db.commit()
            print("SUCCESS: Dummy data seeded into all tables.")

        except Exception as e:
            await db.rollback()
            print("ERROR:", e)
            raise


if __name__ == "__main__":
    asyncio.run(seed())
