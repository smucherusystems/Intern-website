import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse

from app.auth import require_student
from app.config import UPLOAD_DIR, MAX_FILE_SIZE
from app.database import get_db
from app.schemas import ProfileUpdate, ProfileResponse, DocumentResponse

router = APIRouter(prefix="/api/students", tags=["students"])

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT * FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return ProfileResponse(**dict(profile))


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(
    data: ProfileUpdate, current_user: dict = Depends(require_student)
):
    with get_db() as conn:
        conn.execute(
            """UPDATE student_profiles
               SET full_name=?, phone=?, course=?, institution=?, skills=?, bio=?
               WHERE user_id=?""",
            (
                data.full_name, data.phone, data.course,
                data.institution, data.skills, data.bio,
                current_user["id"],
            ),
        )
        profile = conn.execute(
            "SELECT * FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
    return ProfileResponse(**dict(profile))


@router.post("/documents", response_model=DocumentResponse)
async def upload_document(
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(require_student),
):
    if doc_type not in ("cv", "transcript", "certificate"):
        raise HTTPException(
            status_code=400,
            detail="Invalid document type. Must be cv, transcript, or certificate",
        )

    # Validate file extension
    ext = os.path.splitext(file.filename or "file")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and Word documents (.pdf, .doc, .docx) are accepted",
        )

    # Validate MIME type
    if file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and Word documents are accepted",
        )

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Maximum 10 MB")

    # PDF magic bytes check
    if ext == ".pdf" and not contents.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File does not appear to be a valid PDF")

    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        student_id = profile["id"]

    upload_dir = os.path.join(UPLOAD_DIR, str(student_id))
    os.makedirs(upload_dir, exist_ok=True)

    safe_filename = f"{doc_type}_{uuid.uuid4().hex[:8]}{ext}"
    filepath = os.path.join(upload_dir, safe_filename)

    with open(filepath, "wb") as f:
        f.write(contents)

    with get_db() as conn:
        # Replace old document of same type
        old_doc = conn.execute(
            "SELECT filepath FROM documents WHERE student_id = ? AND doc_type = ?",
            (student_id, doc_type),
        ).fetchone()
        if old_doc:
            old_path = old_doc["filepath"]
            if os.path.exists(old_path):
                try:
                    os.remove(old_path)
                except OSError:
                    pass
            conn.execute(
                "DELETE FROM documents WHERE student_id = ? AND doc_type = ?",
                (student_id, doc_type),
            )

        cursor = conn.execute(
            "INSERT INTO documents (student_id, doc_type, filename, filepath) VALUES (?, ?, ?, ?)",
            (student_id, doc_type, file.filename, filepath),
        )
        doc = conn.execute(
            "SELECT * FROM documents WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

    return DocumentResponse(**dict(doc))


@router.get("/documents", response_model=list[DocumentResponse])
async def list_documents(current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            return []
        docs = conn.execute(
            "SELECT * FROM documents WHERE student_id = ?", (profile["id"],)
        ).fetchall()
    return [DocumentResponse(**dict(d)) for d in docs]


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: int, current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        doc = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND student_id = ?",
            (doc_id, profile["id"]),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        if os.path.exists(doc["filepath"]):
            try:
                os.remove(doc["filepath"])
            except OSError:
                pass
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))

    return {"message": "Document deleted"}


@router.get("/documents/{doc_id}/download")
async def download_document(doc_id: int, current_user: dict = Depends(require_student)):
    with get_db() as conn:
        profile = conn.execute(
            "SELECT id FROM student_profiles WHERE user_id = ?", (current_user["id"],)
        ).fetchone()
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")

        doc = conn.execute(
            "SELECT * FROM documents WHERE id = ? AND student_id = ?",
            (doc_id, profile["id"]),
        ).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

    if not os.path.exists(doc["filepath"]):
        raise HTTPException(status_code=404, detail="File not found on server")

    return FileResponse(doc["filepath"], filename=doc["filename"])
