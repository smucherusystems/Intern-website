from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
import re


# ─── Auth ────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    """Public registration — role is always forced to 'student' by the endpoint."""
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class AdminCreateUserRequest(BaseModel):
    """Admin-only: create a user with any role."""
    email: EmailStr
    password: str
    role: str = "student"

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: str) -> str:
        if v not in ("student", "admin"):
            raise ValueError("Role must be 'student' or 'admin'")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int


class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool
    created_at: Optional[str] = None


# ─── Student Profile ──────────────────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    full_name: str = ""
    phone: str = ""
    course: str = ""
    institution: str = ""
    skills: str = "[]"
    bio: str = ""

    @field_validator("phone")
    @classmethod
    def valid_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-]", "", v)
        if cleaned and not re.match(r"^(\+?254|0)\d{9}$", cleaned):
            raise ValueError("Enter a valid Kenyan phone number (e.g. 0712345678)")
        return cleaned


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    phone: str
    course: str
    institution: str
    skills: str
    bio: str


# ─── Document ────────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: int
    student_id: int
    doc_type: str
    filename: str
    uploaded_at: Optional[str] = None


# ─── Company ─────────────────────────────────────────────────────────────────

class CompanyCreate(BaseModel):
    name: str
    email: EmailStr
    category: str = ""
    location: str = ""
    description: str = ""
    contact_person: str = ""
    reporting_location: str = ""
    instructions: str = ""
    verified: bool = False


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    category: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    contact_person: Optional[str] = None
    reporting_location: Optional[str] = None
    instructions: Optional[str] = None
    verified: Optional[bool] = None


class CompanyPublicResponse(BaseModel):
    id: int
    name: str
    category: str
    location: str
    description: str
    verified: bool


class CompanyFullResponse(BaseModel):
    id: int
    name: str
    email: str
    category: str
    location: str
    description: str
    contact_person: str
    reporting_location: str
    instructions: str
    verified: bool
    created_at: Optional[str] = None


# ─── Application ─────────────────────────────────────────────────────────────

# Valid lifecycle statuses
APPLICATION_STATUSES = ("sent", "viewed", "responded", "shortlisted", "accepted", "paid")


class ApplicationCreate(BaseModel):
    company_ids: list[int]

    @field_validator("company_ids")
    @classmethod
    def at_least_one(cls, v: list[int]) -> list[int]:
        if not v:
            raise ValueError("Select at least one company")
        if len(v) > 20:
            raise ValueError("Cannot apply to more than 20 companies at once")
        return v


class ApplicationResponse(BaseModel):
    id: int
    student_id: int
    company_id: int
    company_name: Optional[str] = None
    company_category: Optional[str] = None
    status: str
    email_sent: bool
    applied_at: Optional[str] = None
    updated_at: Optional[str] = None
    payment_status: Optional[str] = None


class ApplicationDetailResponse(BaseModel):
    id: int
    student_id: int
    company_id: int
    company_name: Optional[str] = None
    company_email: Optional[str] = None
    company_category: Optional[str] = None
    company_location: Optional[str] = None
    company_contact_person: Optional[str] = None
    company_reporting_location: Optional[str] = None
    company_instructions: Optional[str] = None
    status: str
    email_sent: bool
    applied_at: Optional[str] = None
    updated_at: Optional[str] = None
    payment_status: Optional[str] = None


class ApplicationStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        # Admin can set these; "paid" is set automatically
        allowed = ("sent", "viewed", "responded", "shortlisted", "accepted")
        if v not in allowed:
            raise ValueError(f"Status must be one of: {', '.join(allowed)}")
        return v


# ─── Payment ─────────────────────────────────────────────────────────────────

class PaymentInitiate(BaseModel):
    application_id: int
    phone_number: str

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-]", "", v)
        if not re.match(r"^(\+?254|0)\d{9}$", cleaned):
            raise ValueError("Enter a valid Kenyan phone number (e.g. 0712345678)")
        return cleaned


class PaymentResponse(BaseModel):
    id: int
    application_id: int
    amount: float
    phone_number: str
    status: str
    mpesa_receipt: str
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


# ─── Admin ───────────────────────────────────────────────────────────────────

class AdminApplicationResponse(BaseModel):
    id: int
    student_id: Optional[int] = None
    company_id: Optional[int] = None
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    student_course: Optional[str] = None
    student_institution: Optional[str] = None
    company_name: Optional[str] = None
    company_category: Optional[str] = None
    status: str
    email_sent: bool
    applied_at: Optional[str] = None
    updated_at: Optional[str] = None


# ─── Notifications ────────────────────────────────────────────────────────────

class NotificationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    is_read: bool
    created_at: Optional[str] = None
