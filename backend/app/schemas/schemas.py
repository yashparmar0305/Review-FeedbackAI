from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="customer", pattern="^(company|customer)$")
    company_name: Optional[str] = Field(default=None, max_length=200)
    industry: Optional[str] = Field(default=None, max_length=120)
    website: Optional[str] = Field(default=None, max_length=500)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    company_id: Optional[int] = None
    company_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Products ----------
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    brand: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None
    product_link: Optional[str] = None
    image_url: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    brand: Optional[str] = Field(default=None, min_length=1, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = None
    product_link: Optional[str] = None
    image_url: Optional[str] = None


class ProductOut(BaseModel):
    id: int
    company_id: int
    company_name: Optional[str] = None
    name: str
    brand: str
    category: str
    description: Optional[str] = None
    product_link: Optional[str] = None
    image_url: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Uploads & Jobs ----------
class UploadResponse(BaseModel):
    upload_id: int
    product_id: int
    filename: str
    total_rows: int
    valid_rows: int
    exact_duplicates_count: int
    invalid_rows_count: int
    status: str


class AnalyzeResponse(BaseModel):
    job_id: str
    product_id: int
    status: str
    stage: str
    progress: int = 5


class JobStatusOut(BaseModel):
    job_id: str
    product_id: int
    status: str
    stage: str
    progress: int
    error_message: Optional[str] = None
    updated_at: datetime


# ---------- Reviews & Analytics ----------
class AspectSentimentOut(BaseModel):
    aspect: str
    sentiment: str
    confidence: float


class ReviewOut(BaseModel):
    id: int
    external_customer_id: Optional[str] = None
    original_text: str
    source: str
    review_date: Optional[str] = None
    is_valid: bool
    invalid_reason: Optional[str] = None
    is_exact_duplicate: bool
    occurrence_count: int
    sentiment: Optional[str] = None
    confidence: Optional[float] = None
    is_mixed: bool = False
    aspects: List[Dict[str, Any]] = Field(default_factory=list)


class FeedbackGroupOut(BaseModel):
    id: int
    topic: str
    sentiment: str
    common_summary: str
    mention_count: int
    distinct_customer_count: int
    is_semantic_cluster: bool
    sample_reviews: List[Dict[str, Any]] = Field(default_factory=list)


class RecommendationOut(BaseModel):
    id: int
    topic: str
    priority: str
    recommendation_text: str
    evidence_mentions: int


class AnalyticsOut(BaseModel):
    product_id: int
    total_reviews: int
    valid_reviews: int
    unique_reviews: int
    exact_duplicates: int
    invalid_records: int
    distinct_customers: int
    positive_count: int
    negative_count: int
    neutral_count: int
    mixed_count: int
    positive_pct: float
    negative_pct: float
    neutral_pct: float
    aspect_breakdown: Dict[str, Any]
    top_issues: List[Dict[str, Any]]
    ai_summary: Optional[Dict[str, Any]] = None
    upload_history: List[Dict[str, Any]] = Field(default_factory=list)


# ---------- Customer ----------
class ProductRequestCreate(BaseModel):
    product_name: str = Field(..., min_length=2, max_length=255)
    brand: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=120)
    product_link: Optional[str] = Field(default=None, max_length=1000)
    notes: Optional[str] = None


class ProductRequestOut(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    product_name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    product_link: Optional[str] = None
    notes: Optional[str] = None
    status: str
    created_at: datetime


# ---------- Admin ----------
class AdminStatusUpdate(BaseModel):
    is_active: Optional[bool] = None
    status: Optional[str] = None
