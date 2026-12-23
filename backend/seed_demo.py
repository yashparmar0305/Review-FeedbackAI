"""Create the local demo customer used for project walkthroughs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]

from app.auth.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models.models import User


def seed_demo():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.query(User).filter(User.email == "customer@demo.com").first()
        if not existing:
            db.add(User(name="Demo Customer", email="customer@demo.com",
                        password_hash=hash_password("Demo@123"), role="customer", is_active=True))
            db.commit()
    print("Demo customer is ready.")


if __name__ == "__main__":
    seed_demo()
