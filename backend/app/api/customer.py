from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.auth.security import get_optional_user
from app.config import get_settings
from app.models.models import User
from app.services.live_product_service import (
    _unique_reviews, fresh_provider_request, get_live_product, next_review_page, search_live_products,
)
from app.services.live_feedback_service import analyze_live_reviews
from app.services.live_product_service import retailer_feedback, google_feedback_excerpts
from app.services.review_collection import start_collection, collection_status

router = APIRouter(prefix="/customer", tags=["Customer Intelligence"])


@router.get("/google-feedback")
def get_google_feedback(title: str = Query(min_length=3, max_length=160), gl: str = Query(default="in", min_length=2, max_length=2)):
    return {"excerpts": google_feedback_excerpts(title, gl, "en")}


@router.get("/retailer-feedback")
def get_retailer_feedback(title: str = Query(min_length=3, max_length=160), gl: str = Query(default="in", min_length=2, max_length=2)):
    return {"excerpts": retailer_feedback(title, gl.lower(), "en")}


@router.get("/live-products/search")
def search_live_product_catalog(
    q: str = Query(..., min_length=2, max_length=160),
    gl: Optional[str] = Query(default=None, min_length=2, max_length=2),
    hl: Optional[str] = Query(default=None, min_length=2, max_length=3),
    fresh: bool = Query(default=False),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Search a localized online catalog for mobile phones."""
    settings = get_settings()
    country = (gl or settings.GOOGLE_SHOPPING_COUNTRY).lower()
    language = (hl or settings.GOOGLE_SHOPPING_LANGUAGE).lower()
    result = search_live_products(q=q.strip(), country=country, language=language)
    return result


@router.get("/live-products/{product_id}")
def get_live_product_details(
    product_id: str,
    fresh: bool = Query(default=False),
    page_token: Optional[str] = Query(default=None, min_length=1),
    gl: Optional[str] = Query(default=None, min_length=2, max_length=2),
    hl: Optional[str] = Query(default=None, min_length=2, max_length=3),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """Fetch online product specifications, ratings, and review samples."""
    settings = get_settings()
    country = (gl or settings.GOOGLE_SHOPPING_COUNTRY).lower()
    language = (hl or settings.GOOGLE_SHOPPING_LANGUAGE).lower()
    request_context = fresh_provider_request.set(fresh)
    try:
        result = get_live_product(product_id=product_id, country=country, language=language, page_token=page_token)
    finally:
        fresh_provider_request.reset(request_context)
    product = result.get("product") or {}
    insights = analyze_live_reviews(product.get("title") or "Mobile phone", product.get("reviews") or [])
    product["reviews"] = insights.pop("reviews")
    product["feedback_insights"] = insights
    return result


class ReviewSample(BaseModel):
    text: str = Field(max_length=20000)
    title: Optional[str] = None
    rating: Optional[float] = None
    author: Optional[str] = None
    date: Optional[str] = None
    source: Optional[str] = None
    url: Optional[str] = None


class ReviewPageRequest(BaseModel):
    title: str = Field(max_length=300)
    page_token: str = Field(min_length=1, max_length=10000)
    cursor: str = Field(min_length=1, max_length=10000)
    reviews: list[ReviewSample] = Field(default_factory=list)


class CollectionRequest(ReviewPageRequest):
    limit: int = Field(default=150, ge=100, le=150)


@router.post("/live-products/{product_id}/collection")
def collect_reviews(product_id: str, payload: CollectionRequest,
                    gl: str = Query(default="in", min_length=2, max_length=2),
                    hl: str = Query(default="en", min_length=2, max_length=3)):
    job = start_collection(product_id, gl, hl, payload.page_token, payload.cursor,
                           [review.model_dump() for review in payload.reviews], payload.limit)
    return {"status": job["status"], "count": len(job["reviews"]), "limit": job["limit"]}


@router.get("/live-products/{product_id}/collection")
def get_collection(product_id: str, title: str = Query(max_length=300),
                   gl: str = Query(default="in", min_length=2, max_length=2),
                   hl: str = Query(default="en", min_length=2, max_length=3)):
    job = collection_status(product_id, gl, hl)
    if not job:
        return {"status": "unavailable", "count": 0}
    if job["status"] == "collecting":
        return {"status": "collecting", "count": len(job["reviews"]), "limit": job["limit"]}
    insights = analyze_live_reviews(title, job["reviews"])
    return {"status": job["status"], "count": len(job["reviews"]), "limit": job["limit"],
            "reviews": insights.pop("reviews"), "feedback_insights": insights}


@router.post("/live-products/{product_id}/reviews/next")
def load_next_reviews(
    product_id: str,
    payload: ReviewPageRequest,
    gl: str = Query(default="in", min_length=2, max_length=2),
    hl: str = Query(default="en", min_length=2, max_length=3),
):
    page, cursor = next_review_page(payload.page_token, payload.cursor, gl, hl)
    previous = []
    for sample in payload.reviews:
        review = sample.model_dump()
        if isinstance(review.get("text"), str) and review["text"].strip():
            previous.append({key: review.get(key) for key in ("text", "title", "rating", "author", "date", "source", "url")})
    insights = analyze_live_reviews(payload.title, _unique_reviews(previous + page))
    return {"reviews": insights.pop("reviews"), "feedback_insights": insights, "reviews_next_page_token": cursor}


