from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_admin
from app.database import get_db
from app.schemas import (
    CompanyCreate,
    CompanyUpdate,
    CompanyFullResponse,
    ApplicationStatusUpdate,
    AdminApplicationResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


# --- Company Management ---

@router.get("/companies", response_model=list[CompanyFullResponse])
async def list_all_companies(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        companies = conn.execute("SELECT * FROM companies ORDER BY created_at DESC").fetchall()
    return [CompanyFullResponse(**dict(c)) for c in companies]


@router.post("/companies", response_model=CompanyFullResponse)
async def create_company(data: CompanyCreate, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO companies (name, email, category, location, description,
            contact_person, reporting_location, instructions, verified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                data.name, data.email, data.category, data.location,
                data.description, data.contact_person, data.reporting_location,
                data.instructions, data.verified,
            ),
        )
        company = conn.execute("SELECT * FROM companies WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return CompanyFullResponse(**dict(company))


@router.put("/companies/{company_id}", response_model=CompanyFullResponse)
async def update_company(company_id: int, data: CompanyUpdate, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Company not found")

        updates = {}
        for field, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                updates[field] = value

        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            values = list(updates.values()) + [company_id]
            conn.execute(f"UPDATE companies SET {set_clause} WHERE id = ?", values)

        company = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
    return CompanyFullResponse(**dict(company))


@router.delete("/companies/{company_id}")
async def delete_company(company_id: int, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM companies WHERE id = ?", (company_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Company not found")
        conn.execute("DELETE FROM companies WHERE id = ?", (company_id,))
    return {"message": "Company deleted"}


# --- Application Management ---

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
    _admin: dict = Depends(require_admin),
):
    valid_statuses = ("sent", "viewed", "responded", "shortlisted", "accepted")
    if data.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}")

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM applications WHERE id = ?", (app_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Application not found")

        conn.execute(
            "UPDATE applications SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (data.status, app_id),
        )

    return {"message": f"Application status updated to {data.status}"}


# --- User Management ---

@router.get("/users", response_model=list[UserResponse])
async def list_users(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        users = conn.execute("SELECT id, email, role, is_active, created_at FROM users ORDER BY created_at DESC").fetchall()
    return [UserResponse(**dict(u)) for u in users]


@router.put("/users/{user_id}/toggle-active")
async def toggle_user_active(user_id: int, _admin: dict = Depends(require_admin)):
    with get_db() as conn:
        user = conn.execute("SELECT id, is_active FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        new_status = not user["is_active"]
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, user_id))

    return {"message": f"User {'activated' if new_status else 'deactivated'}"}


# --- Dashboard Stats ---

@router.get("/stats")
async def get_stats(_admin: dict = Depends(require_admin)):
    with get_db() as conn:
        total_students = conn.execute("SELECT COUNT(*) as c FROM users WHERE role = 'student'").fetchone()["c"]
        total_companies = conn.execute("SELECT COUNT(*) as c FROM companies").fetchone()["c"]
        total_applications = conn.execute("SELECT COUNT(*) as c FROM applications").fetchone()["c"]
        total_payments = conn.execute("SELECT COUNT(*) as c FROM payments WHERE status = 'completed'").fetchone()["c"]

        status_counts = conn.execute(
            "SELECT status, COUNT(*) as count FROM applications GROUP BY status"
        ).fetchall()

    return {
        "total_students": total_students,
        "total_companies": total_companies,
        "total_applications": total_applications,
        "total_payments": total_payments,
        "application_statuses": {row["status"]: row["count"] for row in status_counts},
    }
