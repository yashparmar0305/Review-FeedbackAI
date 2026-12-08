"""Seed demo Company, Customer, and 2 sample products for instant walkthroughs."""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.auth.security import hash_password  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import seed_default_admin  # noqa: E402
from app.models.models import Company, Product, User  # noqa: E402


def seed_demo() -> None:
    Base.metadata.create_all(bind=engine)
    seed_default_admin()
    db = SessionLocal()
    try:
        comp_user = db.query(User).filter(User.email == "company@demo.com").first()
        if not comp_user:
            comp_user = User(
                name="Demo Tech Corp",
                email="company@demo.com",
                password_hash=hash_password("Demo@123"),
                role="company",
                is_active=True,
            )
            db.add(comp_user)
            db.flush()
            company = Company(
                user_id=comp_user.id,
                company_name="Demo Tech Corp",
                industry="Consumer Electronics",
                website="https://example.com",
            )
            db.add(company)
            db.flush()
        else:
            company = comp_user.company

        cust_user = db.query(User).filter(User.email == "customer@demo.com").first()
        if not cust_user:
            db.add(
                User(
                    name="Demo Customer",
                    email="customer@demo.com",
                    password_hash=hash_password("Demo@123"),
                    role="customer",
                    is_active=True,
                )
            )

        for prod_data in [
            {
                "name": "Samsung Galaxy S25",
                "brand": "Samsung",
                "category": "Smartphone",
                "description": "5G Android flagship smartphone with 120Hz AMOLED display and 50MP camera.",
                "product_link": "https://example.com/galaxy-s25",
            },
            {
                "name": "HP Pavilion 15",
                "brand": "HP",
                "category": "Laptop",
                "description": "15.6-inch productivity laptop with 16GB RAM and 512GB SSD.",
                "product_link": "https://example.com/hp-pavilion-15",
            },
        ]:
            exists = db.query(Product).filter(Product.name == prod_data["name"]).first()
            if not exists and company:
                db.add(Product(company_id=company.id, **prod_data))

        db.commit()
        print("Demo accounts and products seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
