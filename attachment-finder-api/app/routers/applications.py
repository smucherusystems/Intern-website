import logging

from fastapi import APIRouter, Depends, HTTPException

from app.auth import require_student
from app.database import get_db
from app.schemas import ApplicationCreate, ApplicationResponse, ApplicationDetailResponse
from app.services.email_service import send_application_email

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/applications", tags=["applications"])

ALLOWED_STATUSES_FOR_DETAIL = ("accepted", "paid")


def _create_notification(conn, user_id: int, title: str, message: str):
    conn.execute(
        "INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)",
        (user_id, title, message),
    )


@router.post("", response_model=list[ApplicationResponse])
async def create_applications(
    data: ApplicationCreate,
    current_user: dict = Depends(require_student),
):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT * FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=400, detail="Complete your profile first")

        profile_dict = dict(profile)
        if not profile_dict["full_name"] or not profile_dict["course"]:
            raise HTTPException(
                status_code=400,
                detail="Complete your profile (name and course required)",
            )

        docs = conn.execute(
            "SELECT * FROM documents WHERE student_id = ?", (profile["id"],)
        ).fetchall()

        results = []
        for company_id in data.company_ids:
            company = conn.execute(
                "SELECT * FROM companies WHERE id = ? AND verified = 1", (company_id,)
            ).fetchone()
            if not company:
                continue

            existing = conn.execute(
                "SELECT id FROM applications WHERE student_id = ? AND company_id = ?",
                (profile["id"], company_id),
            ).fetchone()
            if existing:
                continue

            cursor = conn.execute(
                "INSERT INTO applications (student_id, company_id, status) VALUES (?, ?, 'sent')",
                (profile["id"], company_id),
            )
            app_id = cursor.lastrowid

            email_sent = False
            try:
                await send_application_email(
                    student_profile=profile_dict,
                    student_email=current_user["email"],
                    company=dict(company),
                    documents=[dict(d) for d in docs],
                )
                email_sent = True
            except Exception as exc:
                logger.warning(f"Email to {company['email']} failed: {exc}")

            conn.execute(
                "UPDATE applications SET email_sent = ? WHERE id = ?",
                (email_sent, app_id),
            )

            # In-app notification
            _create_notification(
                conn,
                current_user["id"],
                f"Application sent to {company['name']}",
                f"Your application has been sent to {company['name']}. "
                + ("An email was also delivered." if email_sent else "Email delivery failed — we'll retry."),
            )

            app_row = conn.execute(
                """SELECT a.*, c.name as company_name, c.category as company_category
                   FROM applications a
                   JOIN companies c ON a.company_id = c.id
                   WHERE a.id = ?""",
                (app_id,),
            ).fetchone()
            results.append(ApplicationResponse(**dict(app_row)))

    return results


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            return []

        apps = conn.execute(
            """SELECT a.*, c.name as company_name, c.category as company_category,
               p.status as payment_status
               FROM applications a
               JOIN companies c ON a.company_id = c.id
               LEFT JOIN payments p ON p.application_id = a.id AND p.status = 'completed'
               WHERE a.student_id = ?
               ORDER BY a.applied_at DESC""",
            (profile["id"],),
        ).fetchall()

    return [ApplicationResponse(**dict(a)) for a in apps]


@router.get("/{app_id}", response_model=ApplicationDetailResponse)
async def get_application(app_id: int, current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        app_row = conn.execute(
            """SELECT a.*, c.name as company_name, c.email as company_email,
               c.category as company_category, c.location as company_location,
               c.contact_person as company_contact_person,
               c.reporting_location as company_reporting_location,
               c.instructions as company_instructions,
               p.status as payment_status
               FROM applications a
               JOIN companies c ON a.company_id = c.id
               LEFT JOIN payments p ON p.application_id = a.id AND p.status = 'completed'
               WHERE a.id = ? AND a.student_id = ?""",
            (app_id, profile["id"]),
        ).fetchone()

        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found")

        result = dict(app_row)
        paid = result.get("payment_status") == "completed"

        if result["status"] == "accepted" and not paid:
            # Accepted but not paid — show placeholder
            result["company_contact_person"] = "🔒 Pay success fee to reveal"
            result["company_reporting_location"] = "🔒 Pay success fee to reveal"
            result["company_instructions"] = "🔒 Pay success fee to reveal"
            result["company_email"] = "🔒 Pay success fee to reveal"
        elif result["status"] not in ALLOWED_STATUSES_FOR_DETAIL:
            # Pre-acceptance: hide sensitive fields entirely
            result["company_contact_person"] = None
            result["company_reporting_location"] = None
            result["company_instructions"] = None
            result["company_email"] = None
        elif result["status"] in ALLOWED_STATUSES_FOR_DETAIL and paid:
            # Paid — all details visible (no changes needed)
            pass

    return ApplicationDetailResponse(**result)
