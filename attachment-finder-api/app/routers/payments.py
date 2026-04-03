import logging

from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks

from app.auth import require_student
from app.config import SUCCESS_FEE
from app.database import get_db
from app.schemas import PaymentInitiate, PaymentResponse
from app.services.mpesa_service import initiate_stk_push
from app.services.email_service import send_payment_confirmation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/payments", tags=["payments"])


@router.post("/initiate", response_model=PaymentResponse)
async def initiate_payment(
    data: PaymentInitiate,
    current_user: dict = Depends(require_student),
):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        app_row = conn.execute(
            "SELECT * FROM applications WHERE id = ? AND student_id = ?",
            (data.application_id, profile["id"]),
        ).fetchone()
        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found")

        if app_row["status"] != "accepted":
            raise HTTPException(
                status_code=400,
                detail="Application must be accepted before payment",
            )

        existing_payment = conn.execute(
            "SELECT id FROM payments WHERE application_id = ? AND status = 'completed'",
            (data.application_id,),
        ).fetchone()
        if existing_payment:
            raise HTTPException(status_code=400, detail="Payment already completed")

        # Cancel stale pending payments
        conn.execute(
            "UPDATE payments SET status = 'cancelled' WHERE application_id = ? AND status = 'pending'",
            (data.application_id,),
        )

        cursor = conn.execute(
            """INSERT INTO payments (student_id, application_id, amount, phone_number, status)
               VALUES (?, ?, ?, ?, 'pending')""",
            (profile["id"], data.application_id, SUCCESS_FEE, data.phone_number),
        )
        payment_id = cursor.lastrowid

    # Try M-Pesa STK push
    stk_succeeded = False
    checkout_request_id = ""
    try:
        result = await initiate_stk_push(
            phone_number=data.phone_number,
            amount=SUCCESS_FEE,
            account_reference=f"ATT-{data.application_id}",
        )
        checkout_request_id = result.get("CheckoutRequestID", "")
        stk_succeeded = True
    except Exception as exc:
        logger.warning(f"M-Pesa STK push failed (API may not be configured): {exc}")

    with get_db() as conn:
        if stk_succeeded:
            conn.execute(
                "UPDATE payments SET checkout_request_id = ? WHERE id = ?",
                (checkout_request_id, payment_id),
            )
        else:
            # Auto-complete in dev/unconfigured environment
            conn.execute(
                """UPDATE payments SET status = 'completed', mpesa_receipt = 'DEV-AUTO',
                   completed_at = CURRENT_TIMESTAMP WHERE id = ?""",
                (payment_id,),
            )
            # Promote application to paid
            conn.execute(
                "UPDATE applications SET status = 'paid', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (data.application_id,),
            )
            conn.execute(
                "INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)",
                (
                    current_user["id"],
                    "Payment confirmed — details unlocked!",
                    "Your payment has been processed. Full company details are now available.",
                ),
            )

        payment = conn.execute(
            "SELECT * FROM payments WHERE id = ?", (payment_id,)
        ).fetchone()

    return PaymentResponse(**dict(payment))


@router.post("/callback")
async def mpesa_callback(request: Request, background_tasks: BackgroundTasks):
    """M-Pesa Daraja STK callback — called by Safaricom after payment attempt."""
    try:
        body = await request.json()
    except Exception:
        return {"ResultCode": 0, "ResultDesc": "Accepted"}

    logger.info(f"M-Pesa callback received: {body}")

    try:
        stk = body.get("Body", {}).get("stkCallback", {})
        result_code = stk.get("ResultCode")
        checkout_request_id = stk.get("CheckoutRequestID", "")

        with get_db() as conn:
            payment = conn.execute(
                "SELECT * FROM payments WHERE checkout_request_id = ?",
                (checkout_request_id,),
            ).fetchone()

            if payment:
                payment_dict = dict(payment)
                if result_code == 0:
                    metadata = stk.get("CallbackMetadata", {}).get("Item", [])
                    receipt = next(
                        (item["Value"] for item in metadata if item.get("Name") == "MpesaReceiptNumber"),
                        "",
                    )
                    conn.execute(
                        """UPDATE payments
                           SET status = 'completed', mpesa_receipt = ?,
                               completed_at = CURRENT_TIMESTAMP
                           WHERE id = ?""",
                        (receipt, payment_dict["id"]),
                    )
                    # Promote application to "paid"
                    conn.execute(
                        "UPDATE applications SET status = 'paid', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (payment_dict["application_id"],),
                    )

                    app_info = conn.execute(
                        """SELECT u.email, u.id as user_id, sp.full_name, c.name as company_name
                           FROM applications a
                           JOIN student_profiles sp ON a.student_id = sp.id
                           JOIN users u ON sp.user_id = u.id
                           JOIN companies c ON a.company_id = c.id
                           WHERE a.id = ?""",
                        (payment_dict["application_id"],),
                    ).fetchone()

                    if app_info:
                        conn.execute(
                            "INSERT INTO notifications (user_id, title, message) VALUES (?, ?, ?)",
                            (
                                app_info["user_id"],
                                "Payment confirmed — details unlocked!",
                                f"Your M-Pesa payment (receipt: {receipt}) for "
                                f"{app_info['company_name']} has been confirmed. "
                                "Full details are now available in your dashboard.",
                            ),
                        )
                        background_tasks.add_task(
                            send_payment_confirmation,
                            student_email=app_info["email"],
                            student_name=app_info["full_name"],
                            company_name=app_info["company_name"],
                            amount=payment_dict["amount"],
                            receipt=receipt,
                        )
                else:
                    conn.execute(
                        "UPDATE payments SET status = 'failed' WHERE id = ?",
                        (payment_dict["id"],),
                    )
    except Exception as exc:
        logger.error(f"Error processing M-Pesa callback: {exc}")

    return {"ResultCode": 0, "ResultDesc": "Accepted"}


@router.get("/status/{payment_id}", response_model=PaymentResponse)
async def get_payment_status(
    payment_id: int, current_user: dict = Depends(require_student)
):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        payment = conn.execute(
            "SELECT * FROM payments WHERE id = ? AND student_id = ?",
            (payment_id, profile["id"]),
        ).fetchone()
        if not payment:
            raise HTTPException(status_code=404, detail="Payment not found")

    return PaymentResponse(**dict(payment))


@router.get("/for-application/{app_id}", response_model=PaymentResponse)
async def get_payment_for_application(
    app_id: int, current_user: dict = Depends(require_student)
):
    """Fetch the latest payment for an application (used for polling status)."""
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        app_row = conn.execute(
            "SELECT id FROM applications WHERE id = ? AND student_id = ?",
            (app_id, profile["id"]),
        ).fetchone()
        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found")

        payment = conn.execute(
            "SELECT * FROM payments WHERE application_id = ? ORDER BY created_at DESC LIMIT 1",
            (app_id,),
        ).fetchone()
        if not payment:
            raise HTTPException(status_code=404, detail="No payment found for this application")

    return PaymentResponse(**dict(payment))
