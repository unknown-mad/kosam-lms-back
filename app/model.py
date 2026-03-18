from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, func, Text
from .database import Base


class Contact(Base):
    __tablename__ = "contacts"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class OTP(Base):
    __tablename__ = "otps"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    mobile = Column(String, nullable=False, index=True)
    otp = Column(String(6), nullable=False)
    used = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Token(Base):
    __tablename__ = "tokens"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String, nullable=False, unique=True, index=True)
    mobile = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Permission(Base):
    __tablename__ = "permissions"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    camera = Column(Integer, default=0)
    sms = Column(Integer, default=0)
    storage = Column(Integer, default=0)
    location = Column(Integer, default=0)
    completed = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BureauScore(Base):
    __tablename__ = "bureau_scores"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    loan_id = Column(Integer, nullable=True, index=True)
    score = Column(Integer, nullable=False)
    approved = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    permission_id = Column(Integer, ForeignKey("kosam_uat.permissions.id"), nullable=True, index=True)
    full_name = Column(String, nullable=False)
    pan = Column(String, nullable=False, unique=True, index=True)
    date_of_birth = Column(String, nullable=False)
    father_name = Column(String, nullable=False)
    pincode = Column(String, nullable=False)
    employment_type = Column(String, nullable=False)
    loan_purpose = Column(String, nullable=False)
    user_mobile = Column(String, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Lender(Base):
    __tablename__ = "lenders"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    lender_name = Column(String, nullable=False)
    email = Column(String, nullable=True)

    website = Column(String, nullable=True)
    logo_url = Column(String, nullable=True)
    is_active = Column(Integer, nullable=False, default=1)

    # Grievance officer details
    grievance_officer_name = Column(String, nullable=True)
    grievance_officer_mobile = Column(String, nullable=True)
    grievance_officer_email = Column(String, nullable=True)

        # Loan configuration
    loan_amount_min = Column(Integer, nullable=True)
    loan_amount_max = Column(Integer, nullable=True)
    roi_min = Column(Integer, nullable=True)    # ← change to Float
    roi_max = Column(Integer, nullable=True)    # ← and this too
    tenure_min = Column(Integer, nullable=True)
    tenure_max = Column(Integer, nullable=True)
    processing_fee_min = Column(Integer, nullable=True)
    processing_fee_max = Column(Integer, nullable=True)
    bureau_score_min = Column(Integer, nullable=True)
    bureau_score_max = Column(Integer, nullable=True)
    max_dpd_days = Column(Integer, nullable=True)
    max_dpd_amount = Column(Integer, nullable=True)
    spoc_name = Column(String, nullable=True)
    spoc_mobile = Column(String, nullable=True)
    spoc_email = Column(String, nullable=True)

    # Legal / registration
    gst_no = Column(String, nullable=True)
    cin_no = Column(String, nullable=True)
    pan_no = Column(String, nullable=True)

    # Address
    address_line1 = Column(String, nullable=True)
    address_line2 = Column(String, nullable=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    pincode = Column(String, nullable=True)

    api_username = Column(String, nullable=True)   # login userName
    api_password = Column(String, nullable=True)   # login password
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class LSPConfig(Base):
    """LSP: Lender Selection Process config. Flow: bureau score -> available limit -> assign lender."""
    __tablename__ = "lsp_config"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    min_bureau_score = Column(Integer, nullable=False, default=0)
    max_bureau_score = Column(Integer, nullable=False, default=900)
    available_limit_min = Column(Integer, nullable=False, default=0)
    available_limit_max = Column(Integer, nullable=False, default=500000)
    lender_id = Column(Integer, ForeignKey("kosam_uat.lenders.id"), nullable=False, index=True)
    priority = Column(Integer, nullable=False, default=1)
    is_active = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LenderAssignment(Base):
    __tablename__ = "lender_assignments"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    user_mobile = Column(String, nullable=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    loan_id = Column(Integer, nullable=True, index=True)
    lender_id = Column(Integer, ForeignKey("kosam_uat.lenders.id"), nullable=True, index=True)
    name = Column(String, nullable=True)
    lender_name = Column(String, nullable=True)
    logo_url = Column(String, nullable=True)
    website = Column(String, nullable=True)
    roi_min = Column(Float, nullable=True)
    roi_max = Column(Float, nullable=True)
    processing_fee_min = Column(Integer, nullable=True)
    processing_fee_max = Column(Integer, nullable=True)
    loan_amount_min = Column(Integer, nullable=True)
    loan_amount_max = Column(Integer, nullable=True)
    tenure_min = Column(Integer, nullable=True)
    tenure_max = Column(Integer, nullable=True)
    tenure_min_months = Column(Integer, nullable=True)
    tenure_max_months = Column(Integer, nullable=True)
    recommended = Column(Boolean, default=False)
    reason = Column(String, nullable=True)
    status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Address(Base):
    __tablename__ = "addresses"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    address_type = Column(String, nullable=True)
    address_line1 = Column(String, nullable=False)
    address_line2 = Column(String, nullable=True)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    pincode = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Reference(Base):
    __tablename__ = "references"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    relation = Column(String, nullable=True)
    mobile = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class EmploymentDetail(Base):
    __tablename__ = "employment_details"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    employer_name = Column(String, nullable=True)
    designation = Column(String, nullable=True)
    monthly_income = Column(Float, nullable=True)
    employment_type = Column(String, nullable=True)
    experience_years = Column(Integer, nullable=True)
    office_address = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Selfie(Base):
    __tablename__ = "selfies"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    selfie_url = Column(String, nullable=True)
    verified = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    account_type = Column(String, nullable=True)
    bank_name = Column(String, nullable=True)
    account_number_masked = Column(String, nullable=True)
    upi_id = Column(String, nullable=True)
    status = Column(String, nullable=True, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Approval(Base):
    """Loan approval / loan offer table - approved loan terms for a customer."""
    __tablename__ = "approvals"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    loan_id = Column(Integer, nullable=True, index=True)
    lender_name = Column(String, nullable=True)
    loan_amount = Column(Integer, nullable=True)
    tenure_months = Column(Integer, nullable=True)
    roi_min = Column(Float, nullable=True)
    roi_max = Column(Float, nullable=True)
    interest_rate = Column(Float, nullable=True)
    processing_fee = Column(Integer, nullable=True)
    emi = Column(Float, nullable=True)
    status = Column(String, nullable=True, default="approved")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Loan(Base):
    """Core loan table - disbursal and repayment level fields."""
    __tablename__ = "loans"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # Relationships / identifiers
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=False, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("kosam_uat.products.id"), nullable=True, index=True)

    # Principal & disbursal
              # customer requested amount (₹)
    approved_amount = Column(Integer, nullable=True)            # approved loan amount (₹)
    disbursed_amount = Column(Integer, nullable=True)           # net disbursed to customer (₹)
    processing_fee_amount = Column(Integer, nullable=True)      # absolute fee amount (₹)
    processing_fee_percent = Column(Float, nullable=True)       # fee % used

    # Charges (percentage figures used for calculation)
    platform = Column(Float, nullable=True)
    collection = Column(Float, nullable=True)
    convience = Column(Float, nullable=True)

    # Tenure & interest
    tenure_in_days = Column(Integer, nullable=True)
    repayment_type = Column(Integer, nullable=True)             # 1=Daily,2=Weekly,3=Monthly,4=Bullet,...
    interest_rate = Column(Float, nullable=True)                # ROI per annum (%)
    interest_rate_type = Column(Integer, nullable=True, default=1)  # 1=Flat,2=Reducing

    # Repayment tracking (aggregates)
    emi_amount = Column(Float, nullable=True)
    emi_count = Column(Integer, nullable=True)
    total_repayment_amount = Column(Float, nullable=True)
    outstanding_principal = Column(Float, nullable=True)
    outstanding_interest = Column(Float, nullable=True)
    outstanding_amount = Column(Float, nullable=True)           # principal + interest outstanding

    # Status & timestamps
    status = Column(String, nullable=True, default="active")    # active, closed, overdue, written_off, cancelled
    emi_status = Column(String, nullable=True, default="running")  # running, completed, overdue
    disbursed_at = Column(DateTime(timezone=True), nullable=True)
    closed_date = Column(DateTime(timezone=True), nullable=True)
    tenure_end_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RepaymentSchedule(Base):
    """Per‑installment repayment schedule generated when a loan is disbursed."""
    __tablename__ = "repayment_schedules"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    loan_id = Column(Integer, ForeignKey("kosam_uat.loans.id"), nullable=False, index=True)
    installment_no = Column(Integer, nullable=False)                 # 1..N
    due_date = Column(DateTime(timezone=True), nullable=False)

    # Per‑EMI breakup
    per_emi_principal = Column(Float, nullable=True)
    per_emi_interest = Column(Float, nullable=True)
    per_emi_collection = Column(Float, nullable=True)
    per_emi_platform = Column(Float, nullable=True)
    per_emi_convience = Column(Float, nullable=True)

    # Outstanding after this installment
    outstanding_amount = Column(Float, nullable=True)
    outstanding_principal = Column(Float, nullable=True)
    outstanding_interest = Column(Float, nullable=True)
    outstanding_collection = Column(Float, nullable=True)
    outstanding_platform = Column(Float, nullable=True)
    outstanding_convience = Column(Float, nullable=True)

    repayment_type = Column(Integer, nullable=True)                  # copy of loan.repayment_type
    repayment_amount = Column(Float, nullable=True)                  # EMI amount for this installment

    status = Column(String, nullable=True, default="pending")        # pending, paid, overdue, waived
    emi_status = Column(String, nullable=True, default="pending")    # per‑installment EMI status
    paid_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class LmsUser(Base):
    """LMS users for dashboard login (user_name/password)."""
    __tablename__ = "lms_users"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True, index=True)
    phone = Column(String, nullable=True)
    department = Column(String, nullable=True)
    designation = Column(String, nullable=True)
    address = Column(String, nullable=True)
    user_name = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    status = Column(String, nullable=True, default="active")
    offer_letter_status = Column(String, nullable=True, default="pending")
    kyc_status = Column(String, nullable=True, default="pending")
    privilege = Column(String, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class NegativePincode(Base):
    """Negative / blocked pincodes for underwriting (reject if customer pincode in list)."""
    __tablename__ = "negative_pincodes"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    pincode = Column(String(10), nullable=False, unique=True, index=True)
    reason = Column(String(255), nullable=True)
    is_active = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PanValidation(Base):
    """PAN validation records - name from PAN vs KYC for match check."""
    __tablename__ = "pan_validations"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    pan_number = Column(String(20), nullable=False, index=True)
    pan_name = Column(String(255), nullable=True)  # name as per PAN
    kyc_name = Column(String(255), nullable=True)  # name as per KYC
    match_status = Column(String(50), nullable=True)  # matched, not_matched, pending
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KycValidation(Base):
    """KYC validation - stores KYC name for matching with PAN."""
    __tablename__ = "kyc_validations"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    pan_validation_id = Column(Integer, ForeignKey("kosam_uat.pan_validations.id"), nullable=True, index=True)
    kyc_name = Column(String(255), nullable=True)
    match_status = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AccountValidation(Base):
    """Account / Penny drop / UPI validation - name from penny drop vs UPI for match check."""
    __tablename__ = "account_validations"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    account_holder_name = Column(String(255), nullable=True)  # name from penny drop
    upi_name = Column(String(255), nullable=True)  # name from UPI validation
    match_status = Column(String(50), nullable=True)  # matched, not_matched, pending
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UnderwritingRule(Base):
    """Underwriting rules config: age, bureau score thresholds."""
    __tablename__ = "underwriting_rules"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    rule_name = Column(String(100), nullable=False)
    min_age = Column(Integer, nullable=True)  # reject if age < min_age
    max_age = Column(Integer, nullable=True)  # reject if age > max_age
    min_bureau_score = Column(Integer, nullable=True)  # reject if bureau score < min
    is_active = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ProductLoanTenureBucket(Base):
    """Tenure (days) by loan amount range - dynamic tenure per product based on loan amount."""
    __tablename__ = "product_loan_tenure_buckets"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("kosam_uat.products.id"), nullable=False, index=True)
    min_loan_amount = Column(Integer, nullable=False)
    max_loan_amount = Column(Integer, nullable=False)
    tenure_in_days = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ProductBureauFeeBucket(Base):
    """Processing fee by bureau score range - dynamic fee per product based on customer bureau score."""
    __tablename__ = "product_bureau_fee_buckets"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("kosam_uat.products.id"), nullable=False, index=True)
    min_bureau_score = Column(Integer, nullable=False)  # inclusive
    max_bureau_score = Column(Integer, nullable=False)  # inclusive
    process_fee = Column(Float, nullable=False)  # percentage
    interest_rate = Column(Float, nullable=True)  # percentage - dynamic by bureau score
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Product(Base):
    """Product config - used by Product List and Add/Edit Product."""
    __tablename__ = "products"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_name = Column(String, nullable=False)
    product_type = Column(String, nullable=True, default="Active")
    interest_rate = Column(Float, nullable=True)
    interest_rate_type = Column(Integer, nullable=True, default=1)  # 1=Flat, 2=Reducing
    process_fee = Column(Float, nullable=True)
    tenure_in_days = Column(Integer, nullable=True)
    number_of_emi = Column(Integer, nullable=True)
    platform_charge = Column(Float, nullable=True, default=0)
    collection_charge = Column(Float, nullable=True, default=0)
    convience_charge = Column(Float, nullable=True, default=0)
    first_loan_amount = Column(Integer, nullable=True, default=5000)  # First cycle loan amount (₹)
    increment_per_cycle = Column(Integer, nullable=True, default=5000)  # Increment per next cycle (₹)
    max_loan_amount = Column(Integer, nullable=True)  # Optional cap (₹)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class SaloraLog(Base):
    __tablename__ = "salora_logs"
    __table_args__ = {"schema": "kosam_uat"}
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    # Request context
    endpoint = Column(String(255), nullable=False)      # e.g. /admin/login, /registration
    method = Column(String(10), nullable=False)         # GET/POST/etc.
    status_code = Column(Integer, nullable=True)
    # Auth
    token = Column(Text, nullable=True)                 # Salora access token used
    # Payloads
    request_body = Column(Text, nullable=True)          # JSON string of request
    response_body = Column(Text, nullable=True)         # JSON string of response
    # Error info (if any)
    error = Column(Text, nullable=True)                 # exception message / stack
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ProductUiConfig(Base):
    """Flat snapshot of product config as captured from Add Product UI."""
    __tablename__ = "product_ui_configs"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("kosam_uat.products.id"), nullable=False, index=True)

    product_name = Column(String, nullable=False)
    interest_rate = Column(Float, nullable=True)
    process_fee = Column(Float, nullable=True)
    platform_charge = Column(Float, nullable=True)
    collection_charge = Column(Float, nullable=True)
    convience_charge = Column(Float, nullable=True)

    first_loan_amount = Column(Integer, nullable=True)
    increment_per_cycle = Column(Integer, nullable=True)
    max_loan_amount = Column(Integer, nullable=True)

    # Raw UI payloads stored as JSON text for easy debugging/reporting
    bureau_fee_buckets_json = Column(String, nullable=True)
    loan_tenure_buckets_json = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UserJourneyStatus(Base):
    __tablename__ = "user_journey_status"
    __table_args__ = {"schema": "kosam_uat"}

    id = Column(Integer, primary_key=True, index=True)
    user_mobile = Column(String, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("kosam_uat.profiles.id"), nullable=True, index=True)
    current_step = Column(String, nullable=False)
    permissions_completed = Column(Integer, default=0)
    profile_completed = Column(Integer, default=0)
    bureau_completed = Column(Integer, default=0)
    lender_assignment_completed = Column(Integer, default=0)
    banking_completed = Column(Integer, default=0)
    loan_offer_completed = Column(Integer, default=0)
    loan_detail_completed = Column(Integer, default=0)
    kyc_completed = Column(Integer, default=0)
    selfie_completed = Column(Integer, default=0)
    address_completed = Column(Integer, default=0)
    reference_completed = Column(Integer, default=0)
    account_completed = Column(Integer, default=0)
    employment_completed = Column(Integer, default=0)
    emandate_completed = Column(Integer, default=0)
    e_sign_completed = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
