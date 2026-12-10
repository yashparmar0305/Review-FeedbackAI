from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.security import require_role
from app.database import get_db
from app.models.models import (
    Company,
    Product,
    ProductRequest,
    Review,
    UploadedFile,
    User,
)
from app.schemas.schemas import AdminStatusUpdate

router = APIRouter(prefix="/admin", tags=["Admin Moderation"])


@router.get("/stats")
def get_platform_stats(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return {
        "total_users": db.query(User).count(),
        "total_companies": db.query(Company).count(),
        "total_products": db.query(Product).count(),
        "active_products": db.query(Product).filter(Product.status == "active").count(),
        "total_uploads": db.query(UploadedFile).count(),
        "total_reviews": db.query(Review).count(),
        "pending_requests": db.query(ProductRequest).filter(ProductRequest.status == "pending").count(),
    }


@router.get("/users")
def list_all_users(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "company_name": u.company.company_name if u.company else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    payload: AdminStatusUpdate,
    admin_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin cannot suspend their own account.",
        )
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.get("/products")
def list_all_products(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    products = db.query(Product).order_by(Product.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "brand": p.brand,
            "category": p.category,
            "description": p.description,
            "product_link": p.product_link,
            "image_url": p.image_url,
            "company_name": p.company.company_name if p.company else None,
            "status": p.status,
            "review_count": db.query(Review).filter(Review.product_id == p.id).count(),
            "created_at": p.created_at.isoformat(),
        }
        for p in products
    ]


@router.patch("/products/{product_id}/status")
def update_product_status(
    product_id: int,
    payload: AdminStatusUpdate,
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    if payload.status not in {"active", "hidden"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be 'active' or 'hidden'.",
        )
    product.status = payload.status
    db.commit()
    return {"id": product.id, "status": product.status}


@router.get("/product-requests")
def list_all_product_requests(
    _: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    reqs = db.query(ProductRequest).order_by(ProductRequest.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "user_name": r.user.name if r.user else None,
            "user_email": r.user.email if r.user else None,
            "product_name": r.product_name,
            "brand": r.brand,
            "category": r.category,
            "product_link": r.product_link,
            "notes": r.notes,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in reqs
    ]


@router.patch("/product-requests/{request_id}")
def moderate_product_request(
    request_id: int,
    payload: AdminStatusUpdate,
    admin_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(ProductRequest).filter(ProductRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product request not found.")
    if payload.status not in {"pending", "approved", "rejected"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be pending, approved, or rejected.",
        )
    req.status = payload.status

    # If approved and admin has a company profile (or first company), optionally create product placeholder
    if payload.status == "approved":
        existing_product = db.query(Product).filter(Product.name.ilike(req.product_name)).first()
        if not existing_product:
            company = db.query(Company).filter(Company.user_id == admin_user.id).first()
            if not company:
                company = Company(
                    user_id=admin_user.id,
                    company_name="Platform Catalog",
                    industry="Marketplace",
                )
                db.add(company)
                db.flush()
            db.add(
                Product(
                    company_id=company.id,
                    name=req.product_name,
                    brand=req.brand or "Unspecified",
                    category=req.category or "General",
                    description=req.notes or "Approved from customer product request.",
                    product_link=req.product_link,
                    status="active",
                )
            )

    db.commit()
    return {"id": req.id, "status": req.status}
