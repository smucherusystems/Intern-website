from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# Auth
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    role: str = "student"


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


# Student Profile
class ProfileUpdate(BaseModel):
    full_name: str = ""
    phone: str = ""
    course: str = ""
    institution: str = ""
    skills: str = "[]"
    bio: str = ""


class ProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    phone: str
    course: str
    institution: str
    skills: str
    bio: str


# Document
class DocumentResponse(BaseModel):
    id: int
    student_id: int
    doc_type: str
    filename: str
    uploaded_at: Optional[str] = None


# Company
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


# Application
class ApplicationCreate(BaseModel):
    company_ids: list[int]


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


# Payment
class PaymentInitiate(BaseModel):
    application_id: int
    phone_number: str


class PaymentResponse(BaseModel):
    id: int
    application_id: int
    amount: float
    phone_number: str
    status: str
    mpesa_receipt: str
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


# Admin
class AdminApplicationResponse(BaseModel):
    id: int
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
