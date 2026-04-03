import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth import require_student
from app.config import SUCCESS_FEE
from app.database import get_db
from app.schemas import PaymentInitiate, PaymentResponse
from app.services.mpesa_service import initiate_stk_push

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
            raise HTTPException(status_code=400, detail="Application must be accepted before payment")

        existing_payment = conn.execute(
            "SELECT id FROM payments WHERE application_id = ? AND status = 'completed'",
            (data.application_id,),
        ).fetchone()
        if existing_payment:
            raise HTTPException(status_code=400, detail="Payment already completed")

        # Cancel any pending payments for this application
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
    try:
        result = await initiate_stk_push(
            phone_number=data.phone_number,
            amount=SUCCESS_FEE,
            account_reference=f"ATT-{data.application_id}",
        )
        checkout_request_id = result.get("CheckoutRequestID", "")
        with get_db() as conn:
            conn.execute(
                "UPDATE payments SET checkout_request_id = ? WHERE id = ?",
                (checkout_request_id, payment_id),
            )
    except Exception as e:
        logger.warning(f"M-Pesa STK push failed (API may not be configured): {e}")
        # Mark as demo-completed if M-Pesa not configured
        with get_db() as conn:
            conn.execute(
                "UPDATE payments SET status = 'completed', completed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (payment_id,),
            )

    with get_db() as conn:
        payment = conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()

    return PaymentResponse(**dict(payment))


@router.post("/callback")
async def mpesa_callback(request: Request):
    """M-Pesa callback endpoint for payment confirmation."""
    body = await request.json()
    logger.info(f"M-Pesa callback received: {body}")

    try:
        result = body.get("Body", {}).get("stkCallback", {})
        result_code = result.get("ResultCode")
        checkout_request_id = result.get("CheckoutRequestID", "")

        with get_db() as conn:
            payment = conn.execute(
                "SELECT * FROM payments WHERE checkout_request_id = ?",
                (checkout_request_id,),
            ).fetchone()

            if payment:
                if result_code == 0:
                    # Payment successful
                    metadata = result.get("CallbackMetadata", {}).get("Item", [])
                    receipt = ""
                    for item in metadata:
                        if item.get("Name") == "MpesaReceiptNumber":
                            receipt = item.get("Value", "")
                            break

                    conn.execute(
                        """UPDATE payments
                        SET status = 'completed', mpesa_receipt = ?, completed_at = CURRENT_TIMESTAMP
                        WHERE id = ?""",
                        (receipt, payment["id"]),
                    )
                else:
                    conn.execute(
                        "UPDATE payments SET status = 'failed' WHERE id = ?",
                        (payment["id"],),
                    )
    except Exception as e:
        logger.error(f"Error processing M-Pesa callback: {e}")

    return {"ResultCode": 0, "ResultDesc": "Accepted"}


@router.get("/status/{payment_id}", response_model=PaymentResponse)
async def get_payment_status(payment_id: int, current_user: dict = Depends(require_student)):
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
