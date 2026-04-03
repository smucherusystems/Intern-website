from fastapi import APIRouter, HTTPException, status, Depends

from app.auth import hash_password, verify_password, create_access_token, get_current_user
from app.database import get_db
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: RegisterRequest):
    """Public registration — always creates a student account regardless of role field."""
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (data.email,)
        ).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")

        hashed = hash_password(data.password)
        cursor = conn.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (data.email, hashed, "student"),  # always student — admin must be created by another admin
        )
        user_id = cursor.lastrowid

        conn.execute(
            "INSERT INTO student_profiles (user_id) VALUES (?)",
            (user_id,),
        )

    token = create_access_token({"sub": str(user_id), "role": "student"})
    return TokenResponse(access_token=token, role="student", user_id=user_id)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest):
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, email, password_hash, role, is_active FROM users WHERE email = ?",
            (data.email,),
        ).fetchone()

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user["is_active"]:
        raise HTTPException(status_code=403, detail="Account deactivated")

    token = create_access_token({"sub": str(user["id"]), "role": user["role"]})
    return TokenResponse(access_token=token, role=user["role"], user_id=user["id"])


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(**current_user)
