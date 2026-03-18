"""LMS Admin login API - matches frontend expected format (/login/loginUser)."""
import hashlib
import json
import secrets
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..model import LmsUser
from ..jwt_utils import create_access_token

router = APIRouter(prefix="/login", tags=["login"])


class LoginRequest(BaseModel):
    user_name: str
    password: str


class CreateLmsUserRequest(BaseModel):
    """Matches EmployeeForm payload from frontend."""
    user_name: str
    name: str | None = None
    phoneNumber: str | None = None
    email: str | None = None
    gender: int | None = None
    groupId: int | None = None
    isActive: int = 1
    admin: int = 0
    dept: str | None = None
    designation: str | None = None
    password: str
    address: str | None = None
    joiningDate: str | None = None


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


@router.get("/employees")
async def get_employees(
    userId: int | None = Query(None, description="Filter by user ID"),
    userName: str | None = Query(None, description="Filter by username"),
    is_active: int | None = Query(None, description="1=Active, 0=Inactive"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get employee list - returns format expected by frontend.
    """
    q = select(LmsUser)
    if userId is not None:
        q = q.where(LmsUser.id == userId)
    if userName:
        q = q.where(LmsUser.user_name.ilike(f"%{userName}%"))
    if is_active is not None:
        status_val = "active" if is_active == 1 else "inactive"
        q = q.where(LmsUser.status == status_val)
    q = q.order_by(LmsUser.id)
    result = await db.execute(q)
    users = result.scalars().all()
    rows = []
    for u in users:
        pr = {}
        if u.privilege:
            try:
                pr = json.loads(u.privilege) if isinstance(u.privilege, str) else u.privilege
            except (json.JSONDecodeError, TypeError):
                pass
        rows.append({
            "user_id": u.id,
            "user_name": u.user_name,
            "name": u.name or "",
            "dept": u.department or "",
            "email": u.email or "",
            "phone_number": u.phone or "",
            "is_active": 1 if u.status == "active" else 0,
            "address": u.address or "",
            "designation": u.designation or "",
            "group_id": pr.get("groupId") if isinstance(pr.get("groupId"), int) else (pr.get("groupId") or 0),
            "create_date": u.created_at.strftime("%Y-%m-%d %H:%M:%S") if u.created_at else "",
        })
    return rows


@router.post("/loginUser")
async def login_user(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Admin login - matches frontend expected format.
    Body: { user_name: str, password: str }
    Returns: { token, privilege, user_name, message }
    Token is a JWT used for Authorization: Bearer <token>.
    """
    user_name = body.user_name
    password = body.password
    pw_hash = _hash_password(password)
    result = await db.execute(
        select(LmsUser).where(
            LmsUser.user_name == user_name,
            LmsUser.password_hash == pw_hash,
        )
    )
    lms_user = result.scalar_one_or_none()
    if not lms_user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # Issue JWT token
    token = create_access_token(
        {
            "sub": lms_user.user_name,
            "id": lms_user.id,
            "user_name": lms_user.user_name,
        }
    )

    return {
        "token": token,
        "privilege": lms_user.privilege or "{}",
        "user_name": lms_user.user_name,
        "message": "Login successful",
    }


@router.post("/create")
async def create_lms_user(
    body: CreateLmsUserRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Create user/employee - matches EmployeeForm payload.
    Body: user_name, name, phoneNumber, email, gender, groupId, isActive, admin, dept, designation, password, address, joiningDate
    """
    if not body.user_name or not body.password:
        raise HTTPException(status_code=400, detail="user_name and password required")
    pw_hash = _hash_password(body.password)
    status_str = "active" if body.isActive == 1 else "inactive"
    privilege = {"groupId": body.groupId, "admin": body.admin == 1, "gender": body.gender, "joiningDate": body.joiningDate}
    lms_user = LmsUser(
        name=body.name,
        email=body.email,
        phone=body.phoneNumber,
        department=body.dept,
        designation=body.designation,
        address=body.address,
        user_name=body.user_name,
        password_hash=pw_hash,
        status=status_str,
        privilege=json.dumps(privilege),
    )
    db.add(lms_user)
    await db.commit()
    await db.refresh(lms_user)
    return {
        "id": lms_user.id,
        "user_name": lms_user.user_name,
        "name": lms_user.name,
        "email": lms_user.email,
        "status": lms_user.status,
        "message": "LMS user created",
    }
