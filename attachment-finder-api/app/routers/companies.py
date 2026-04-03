from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.database import get_db
from app.schemas import CompanyPublicResponse

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.get("", response_model=list[CompanyPublicResponse])
async def list_companies(
    category: str = "",
    _current_user: dict = Depends(get_current_user),
):
    with get_db() as conn:
        if category:
            companies = conn.execute(
                "SELECT id, name, category, location, description, verified FROM companies WHERE verified = 1 AND category = ?",
                (category,),
            ).fetchall()
        else:
            companies = conn.execute(
                "SELECT id, name, category, location, description, verified FROM companies WHERE verified = 1"
            ).fetchall()
    return [CompanyPublicResponse(**dict(c)) for c in companies]


@router.get("/categories")
async def list_categories(_current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM companies WHERE verified = 1 AND category != '' ORDER BY category"
        ).fetchall()
    return [row["category"] for row in rows]
