import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from dotenv import load_dotenv

# Ensure project root (for ai_engine & workers) is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from app.api import admin, auth, customer, products  # noqa: E402
from app.auth.security import hash_password  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models.models import User  # noqa: E402

settings = get_settings()


def seed_default_admin() -> None:
    """Create a default admin account on first startup if none exists."""
    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if not existing_admin:
            db.add(
                User(
                    name="Platform Admin",
                    email="admin@feedbackai.com",
                    password_hash=hash_password("Admin@123"),
                    role="admin",
                    is_active=True,
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if os.getenv("SEED_DEFAULT_ADMIN", "true").lower() == "true":
        seed_default_admin()
    if os.getenv("AUTO_SEED_DEMO", "false").lower() == "true":
        from seed_demo import seed_demo

        seed_demo()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(customer.router)
app.include_router(admin.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}
