from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.database import get_db
from app.schemas import NotificationResponse

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        notifications = conn.execute(
            """SELECT * FROM notifications WHERE user_id = ?
               ORDER BY created_at DESC LIMIT 50""",
            (current_user["id"],),
        ).fetchall()
    return [NotificationResponse(**dict(n)) for n in notifications]


@router.get("/unread-count")
async def unread_count(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        count = conn.execute(
            "SELECT COUNT(*) as c FROM notifications WHERE user_id = ? AND is_read = 0",
            (current_user["id"],),
        ).fetchone()["c"]
    return {"count": count}


@router.put("/{notification_id}/read")
async def mark_read(notification_id: int, current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
            (notification_id, current_user["id"]),
        )
    return {"message": "Marked as read"}


@router.put("/read-all")
async def mark_all_read(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ?",
            (current_user["id"],),
        )
    return {"message": "All notifications marked as read"}
