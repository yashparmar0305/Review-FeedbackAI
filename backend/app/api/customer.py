from typing import List, Optional
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.auth.security import get_current_user, get_optional_user
from app.database import get_db
from app.models.models import Product, ProductRequest, SavedProduct, User
from app.schemas.schemas import ProductOut, ProductRequestCreate, ProductRequestOut
from app.services.analytics_service import (
    build_product_analytics_payload,
    fetch_groups_with_samples,
    fetch_reviews_serialized,
)
from app.services.live_product_service import get_live_product, search_live_products

router = APIRouter(prefix="/customer", tags=["Customer Intelligence"])


def _serialize_product_out(p: Product, preview: bool = False) -> ProductOut:
    description = p.description
    if preview and description:
        preview_length = max(1, min(160, math.ceil(len(description) * 0.1)))
        description = description[:preview_length].rstrip() + ("…" if len(description) > preview_length else "")
    return ProductOut(
        id=p.id,
        company_id=p.company_id,
        company_name=p.company.company_name if p.company else None,
        name=p.name,
        brand=p.brand,
        category=p.category,
        description=description,
        product_link=None if preview else p.product_link,
        image_url=p.image_url,
        status=p.status,
        created_at=p.created_at,
    )


@router.get("/products/search", response_model=List[ProductOut])
def search_products(
    q: Optional[str] = Query(default=""),
    category: Optional[str] = Query(default=""),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.status == "active")
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(term),
                Product.brand.ilike(term),
                Product.category.ilike(term),
                Product.product_link.ilike(term),
            )
        )
    if category and category.strip():
        query = query.filter(Product.category.ilike(f"%{category.strip()}%"))

    products = query.order_by(Product.created_at.desc()).all()
    return [_serialize_product_out(p, preview=current_user is None) for p in products]


@router.get("/live-products/search")
def search_live_product_catalog(
    q: str = Query(..., min_length=2, max_length=160),
    gl: Optional[str] = Query(default=None, min_length=2, max_length=2),
    hl: Optional[str] = Query(default=None, min_length=2, max_length=3),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Search a localized online catalog for mobile phones and laptops."""
    settings = get_settings()
    country = (gl or settings.GOOGLE_SHOPPING_COUNTRY).lower()
    language = (hl or settings.GOOGLE_SHOPPING_LANGUAGE).lower()
    result = search_live_products(q=q.strip(), country=country, language=language)
    if current_user is None:
        for item in result.get("results", []):
            description = item.get("description") or ""
            preview_length = max(1, min(120, math.ceil(len(description) * 0.1))) if description else 0
            item["description"] = description[:preview_length] + ("…" if len(description) > preview_length else "")
    return result


@router.get("/live-products/{product_id}")
def get_live_product_details(
    product_id: str,
    page_token: Optional[str] = Query(default=None, min_length=1),
    gl: Optional[str] = Query(default=None, min_length=2, max_length=2),
    hl: Optional[str] = Query(default=None, min_length=2, max_length=3),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Fetch online product specifications, ratings, and review samples."""
    settings = get_settings()
    country = (gl or settings.GOOGLE_SHOPPING_COUNTRY).lower()
    language = (hl or settings.GOOGLE_SHOPPING_LANGUAGE).lower()
    result = get_live_product(product_id=product_id, country=country, language=language, page_token=page_token)
    if current_user:
        return result

    product = result.get("product") or {}
    description = product.get("description") or ""
    preview_length = max(1, min(160, math.ceil(len(description) * 0.1))) if description else 0
    preview_reviews = product.get("reviews") or []
    if preview_reviews:
        review_text = preview_reviews[0].get("text") or ""
        review_length = max(1, min(120, math.ceil(len(review_text) * 0.1))) if review_text else 0
        preview_reviews = [{**preview_reviews[0], "text": review_text[:review_length] + ("…" if len(review_text) > review_length else "")}]
    result["product"] = {
        "title": product.get("title"),
        "brand": product.get("brand"),
        "description": description[:preview_length] + ("…" if len(description) > preview_length else ""),
        "images": (product.get("images") or [])[:1],
        "rating": product.get("rating"),
        "review_count": product.get("review_count"),
        "price_range": product.get("price_range"),
        "reviews": preview_reviews,
    }
    result["is_preview"] = True
    return result


@router.get("/products/compare")
def compare_products(
    ids: str = Query(..., description="Comma-separated product IDs (2 to 3)"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        id_list = [int(x.strip()) for x in ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid product IDs.") from exc

    unique_ids = list(dict.fromkeys(id_list))
    if len(unique_ids) < 2 or len(unique_ids) > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Select 2 or 3 products to compare.",
        )

    compared = []
    for pid in unique_ids:
        product = db.query(Product).filter(Product.id == pid, Product.status == "active").first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Active product {pid} not found.",
            )
        analytics = build_product_analytics_payload(db, pid)
        compared.append(
            {
                "product": _serialize_product_out(product).model_dump(),
                "analytics": analytics,
            }
        )
    return {"items": compared}


@router.get("/products/{product_id}/insights")
def get_customer_product_insights(
    product_id: int,
    sentiment: Optional[str] = Query(default=""),
    keyword: Optional[str] = Query(default=""),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Public customer insights keeping AI summaries strictly separate from original reviews."""
    product = db.query(Product).filter(Product.id == product_id, Product.status == "active").first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    if current_user is None:
        preview = fetch_reviews_serialized(db=db, product_id=product_id, limit=1, offset=0)
        sample_review = None
        if preview["items"]:
            review_text = preview["items"][0]["original_text"]
            preview_length = max(1, min(120, math.ceil(len(review_text) * 0.1)))
            sample_review = {
                "text": review_text[:preview_length] + ("…" if len(review_text) > preview_length else ""),
                "source": preview["items"][0]["source"],
            }
        return {
            "is_preview": True,
            "product": _serialize_product_out(product, preview=True).model_dump(),
            "review_total": preview["total"],
            "preview_review": sample_review,
        }

    analytics = build_product_analytics_payload(db, product_id)
    groups = fetch_groups_with_samples(db, product_id)
    reviews_data = fetch_reviews_serialized(
        db=db,
        product_id=product_id,
        sentiment=sentiment or "",
        keyword=keyword or "",
        limit=limit,
        offset=offset,
    )

    return {
        "is_preview": False,
        "product": _serialize_product_out(product).model_dump(),
        "metrics": {
            "total_reviews": analytics["total_reviews"],
            "valid_reviews": analytics["valid_reviews"],
            "unique_reviews": analytics["unique_reviews"],
            "distinct_customers": analytics["distinct_customers"],
            "positive_count": analytics["positive_count"],
            "negative_count": analytics["negative_count"],
            "neutral_count": analytics["neutral_count"],
            "mixed_count": analytics["mixed_count"],
            "positive_pct": analytics["positive_pct"],
            "negative_pct": analytics["negative_pct"],
            "neutral_pct": analytics["neutral_pct"],
            "aspect_breakdown": analytics["aspect_breakdown"],
            "top_issues": analytics["top_issues"],
        },
        "ai_summary": analytics["ai_summary"],
        "common_themes": groups[:10],
        "original_reviews": reviews_data,
    }


@router.get("/favourites", response_model=List[ProductOut])
def list_favourites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved = (
        db.query(SavedProduct)
        .filter(SavedProduct.user_id == current_user.id)
        .order_by(SavedProduct.created_at.desc())
        .all()
    )
    return [_serialize_product_out(s.product) for s in saved if s.product and s.product.status == "active"]


@router.post("/favourites/{product_id}", status_code=status.HTTP_201_CREATED)
def add_favourite(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id, Product.status == "active").first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    exists = (
        db.query(SavedProduct)
        .filter(SavedProduct.user_id == current_user.id, SavedProduct.product_id == product_id)
        .first()
    )
    if not exists:
        db.add(SavedProduct(user_id=current_user.id, product_id=product_id))
        db.commit()
    return {"message": "Product saved to favourites.", "product_id": product_id}


@router.delete("/favourites/{product_id}")
def remove_favourite(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved = (
        db.query(SavedProduct)
        .filter(SavedProduct.user_id == current_user.id, SavedProduct.product_id == product_id)
        .first()
    )
    if saved:
        db.delete(saved)
        db.commit()
    return {"message": "Removed from favourites.", "product_id": product_id}


@router.post("/product-requests", response_model=ProductRequestOut, status_code=status.HTTP_201_CREATED)
def submit_product_request(
    payload: ProductRequestCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = ProductRequest(
        user_id=current_user.id,
        product_name=payload.product_name.strip(),
        brand=payload.brand.strip() if payload.brand else None,
        category=payload.category.strip() if payload.category else None,
        product_link=payload.product_link.strip() if payload.product_link else None,
        notes=payload.notes.strip() if payload.notes else None,
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return ProductRequestOut(
        id=req.id,
        user_id=req.user_id,
        user_name=current_user.name,
        product_name=req.product_name,
        brand=req.brand,
        category=req.category,
        product_link=req.product_link,
        notes=req.notes,
        status=req.status,
        created_at=req.created_at,
    )


@router.get("/product-requests", response_model=List[ProductRequestOut])
def list_my_product_requests(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reqs = (
        db.query(ProductRequest)
        .filter(ProductRequest.user_id == current_user.id)
        .order_by(ProductRequest.created_at.desc())
        .all()
    )
    return [
        ProductRequestOut(
            id=r.id,
            user_id=r.user_id,
            user_name=current_user.name,
            product_name=r.product_name,
            brand=r.brand,
            category=r.category,
            product_link=r.product_link,
            notes=r.notes,
            status=r.status,
            created_at=r.created_at,
        )
        for r in reqs
    ]
