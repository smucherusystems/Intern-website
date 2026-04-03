import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.database import init_db
from app.config import UPLOAD_DIR
from app.routers import auth, students, companies, applications, payments, admin
from app.routers import notifications

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Rate limiter (keyed by IP)
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    logger.info("Database initialized and upload directory ready")
    yield


app = FastAPI(
    title="Attachment Finder Kenya API",
    version="2.0.0",
    description="Connecting Kenyan students with industrial attachment opportunities",
    lifespan=lifespan,
)

# Rate limiting middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# CORS — allow all origins for full-stack dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(students.router)
app.include_router(companies.router)
app.include_router(applications.router)
app.include_router(payments.router)
app.include_router(admin.router)
app.include_router(notifications.router)


@app.get("/healthz", tags=["health"])
async def healthz():
    return {"status": "ok", "version": "2.0.0"}
