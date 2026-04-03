import logging

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from app.auth import require_admin, hash_password
from app.database import get_db
from app.schemas import (
    AdminCreateUserRequest,
    CompanyCreate,
    CompanyUpdate,
    CompanyFullResponse,
    ApplicationStatusUpdate,
    AdminApplicationResponse,
    UserResponse,
)
from app.services.email_service import send_status_notification

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _create_notification(conn, user_id: int, title: str, message: str):
    conn.execute(
        "INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)",
        (user_id, title, message),
    )


# ─── Company Management ───────────────────────────────────────────────────────

@router.get("/companies", response_model=list[CompanyFullResponse])
async def list_all_companies(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        companies = conn.execute(
            "SELECT * FROM companies ORDER BY created_at DESC"
        ).fetchall()
    return [CompanyFullResponse(**dict(c)) for c in companies]


@router.post("/companies", response_model=CompanyFullResponse)
async def create_company(data: CompanyCreate, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO companies
              (name, email, category, location, description,
               contact_person, reporting_location, instructions, verified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data.name, data.email, data.category, data.location,
                data.description, data.contact_person, data.reporting_location,
                data.instructions, data.verified,
            ),
        )
        company = conn.execute(
            "SELECT * FROM companies WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return CompanyFullResponse(**dict(company))


@router.put("/companies/{company_id}", response_model=CompanyFullResponse)
async def update_company(
    company_id: int, data: CompanyUpdate, _admin: dict = Depends(require_admin)
):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Company not found")

        updates = {
            k: v
            for k, v in data.model_dump(exclude_unset=True).items()
            if v is not None
        }
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values()) + [company_id]
            conn.execute(f"UPDATE companies SET {set_clause} WHERE id = ?", values)

        company = conn.execute(
            "SELECT * FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
    return CompanyFullResponse(**dict(company))


@router.delete("/companies/{company_id}")
async def delete_company(company_id: int, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Company not found")
        conn.execute("DELETE FROM companies WHERE id = ?", (company_id,))
    return {"message": "Company deleted"}


@router.put("/companies/{company_id}/verify")
async def toggle_company_verification(
    company_id: int, _admin: dict = Depends(require_admin)
):
    with get_db() as conn:
        company = conn.execute(
            "SELECT id, verified FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")
        new_state = not company["verified"]
        conn.execute(
            "UPDATE companies SET verified = ? WHERE id = ?", (new_state, company_id)
        )
    return {"verified": new_state, "message": f"Company {'verified' if new_state else 'unverified'}"}


# ─── Application Management ───────────────────────────────────────────────────

@router.get("/applications", response_model=list[AdminApplicationResponse])
async def list_all_applications(
    status: str = "",
    _admin: dict = Depends(require_admin),
):
    with get_db() as conn:
        query = """
            SELECT a.*,
              sp.full_name as student_name, u.email as student_email,
              sp.course as student_course, sp.institution as student_institution,
              c.name as company_name, c.category as company_category
            FROM applications a
            JOIN student_profiles sp ON a.student_id = sp.id
            JOIN users u ON sp.user_id = u.id
            JOIN companies c ON a.company_id = c.id
        """
        params: list = []
        if status:
            query += " WHERE a.status = ?"
            params.append(status)
        query += " ORDER BY a.applied_at DESC"
        apps = conn.execute(query, params).fetchall()
    return [AdminApplicationResponse(**dict(a)) for a in apps]


@router.put("/applications/{app_id}/status")
async def update_application_status(
    app_id: int,
    data: ApplicationStatusUpdate,
    background_tasks: BackgroundTasks,
    _admin: dict = Depends(require_admin),
):
    with get_db() as conn:
        app_row = conn.execute(
            """SELECT a.*, sp.full_name as student_name, u.email as student_email,
               u.id as user_id, c.name as company_name
               FROM applications a
               JOIN student_profiles sp ON a.student_id = sp.id
               JOIN users u ON sp.user_id = u.id
               JOIN companies c ON a.company_id = c.id
               WHERE a.id = ?""",
            (app_id,),
        ).fetchone()
        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found")

        old_status = app_row["status"]
        conn.execute(
            "UPDATE applications SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (data.status, app_id),
        )

        # Create in-app notification
        notification_messages = {
            "viewed": (
                f"Your application to {app_row['company_name']} was viewed",
                f"{app_row['company_name']} has viewed your application.",
            ),
            "responded": (
                f"{app_row['company_name']} responded to your application",
                f"You received a response from {app_row['company_name']}. Check your dashboard.",
            ),
            "shortlisted": (
                f"Shortlisted by {app_row['company_name']}!",
                f"Great news! You have been shortlisted by {app_row['company_name']}.",
            ),
            "accepted": (
                f"Accepted by {app_row['company_name']} — Action Required",
                f"You have been accepted by {app_row['company_name']}. Pay the success fee to unlock full details.",
            ),
        }
        if data.status in notification_messages and old_status != data.status:
            title, message = notification_messages[data.status]
            _create_notification(conn, app_row["user_id"], title, message)

    # Send email notification in background (non-blocking)
    if old_status != data.status:
        background_tasks.add_task(
            send_status_notification,
            student_email=app_row["student_email"],
            student_name=app_row["student_name"],
            company_name=app_row["company_name"],
            new_status=data.status,
        )

    return {"message": f"Application status updated to {data.status}"}


# ─── User Management ──────────────────────────────────────────────────────────

@router.get("/users", response_model=list[UserResponse])
async def list_users(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        users = conn.execute(
            "SELECT id, email, role, is_active, created_at FROM users ORDER BY created_at DESC"
        ).fetchall()
    return [UserResponse(**dict(u)) for u in users]


@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(data: AdminCreateUserRequest, _admin: dict = Depends(require_admin)):
    """Admin-only: create a student or admin account securely."""
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (data.email,)
        ).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        hashed = hash_password(data.password)
        cursor = conn.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (data.email, hashed, data.role),
        )
        user_id = cursor.lastrowid

        if data.role == "student":
            conn.execute("INSERT INTO student_profiles (user_id) VALUES (?)", (user_id,))

        user = conn.execute(
            "SELECT id, email, role, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    return UserResponse(**dict(user))


@router.put("/users/{user_id}/toggle-active")
async def toggle_user_active(user_id: int, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, is_active FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        new_status = not user["is_active"]
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, user_id))
    return {"message": f"User {'activated' if new_status else 'deactivated'}"}


# ─── Dashboard Stats ──────────────────────────────────────────────────────────

@router.get("/stats")
async def get_stats(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        total_students = conn.execute(
            "SELECT COUNT(*) as c FROM users WHERE role = 'student'"
        ).fetchone()["c"]
        total_companies = conn.execute(
            "SELECT COUNT(*) as c FROM companies"
        ).fetchone()["c"]
        verified_companies = conn.execute(
            "SELECT COUNT(*) as c FROM companies WHERE verified = 1"
        ).fetchone()["c"]
        total_applications = conn.execute(
            "SELECT COUNT(*) as c FROM applications"
        ).fetchone()["c"]
        total_payments = conn.execute(
            "SELECT COUNT(*) as c FROM payments WHERE status = 'completed'"
        ).fetchone()["c"]
        revenue = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) as total FROM payments WHERE status = 'completed'"
        ).fetchone()["total"]

        status_counts = conn.execute(
            "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
        ).fetchall()
        recent_apps = conn.execute(
            """SELECT a.applied_at, sp.full_name as student, c.name as company, a.status
               FROM applications a
               JOIN student_profiles sp ON a.student_id = sp.id
               JOIN companies c ON a.company_id = c.id
               ORDER BY a.applied_at DESC LIMIT 10"""
        ).fetchall()

    return {
        "total_students": total_students,
        "total_companies": total_companies,
        "verified_companies": verified_companies,
        "total_applications": total_applications,
        "total_payments": total_payments,
        "total_revenue_kes": float(revenue),
        "application_statuses": {row["status"]: row["count"] for row in status_counts},
        "recent_applications": [dict(r) for r in recent_apps],
    }
