from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="customer")  # company | customer | admin
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    company = relationship("Company", back_populates="user", uselist=False, cascade="all, delete-orphan")
    saved_products = relationship("SavedProduct", back_populates="user", cascade="all, delete-orphan")
    product_requests = relationship("ProductRequest", back_populates="user", cascade="all, delete-orphan")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    company_name = Column(String(200), nullable=False)
    industry = Column(String(120), nullable=True)
    website = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="company")
    products = relationship("Product", back_populates="company", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    brand = Column(String(120), nullable=False, index=True)
    category = Column(String(120), nullable=False, index=True)
    description = Column(Text, nullable=True)
    product_link = Column(String(1000), nullable=True)
    image_url = Column(String(1000), nullable=True)
    status = Column(String(32), nullable=False, default="active")  # active | hidden
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    company = relationship("Company", back_populates="products")
    uploaded_files = relationship("UploadedFile", back_populates="product", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")
    feedback_groups = relationship("FeedbackGroup", back_populates="product", cascade="all, delete-orphan")
    ai_summary = relationship("AISummary", back_populates="product", uselist=False, cascade="all, delete-orphan")
    product_insight = relationship("ProductInsight", back_populates="product", uselist=False, cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="product", cascade="all, delete-orphan")
    saved_by = relationship("SavedProduct", back_populates="product", cascade="all, delete-orphan")
    analysis_jobs = relationship("AnalysisJob", back_populates="product", cascade="all, delete-orphan")


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(1000), nullable=False)
    total_rows = Column(Integer, nullable=False, default=0)
    valid_rows = Column(Integer, nullable=False, default=0)
    exact_duplicates_count = Column(Integer, nullable=False, default=0)
    invalid_rows_count = Column(Integer, nullable=False, default=0)
    status = Column(String(32), nullable=False, default="uploaded")  # uploaded | processing | completed | failed
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="uploaded_files")
    reviews = relationship("Review", back_populates="uploaded_file", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    upload_id = Column(Integer, ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=False, index=True)
    external_customer_id = Column(String(120), nullable=True, index=True)
    original_text = Column(Text, nullable=False)
    cleaned_text = Column(Text, nullable=True)
    text_hash = Column(String(64), nullable=True, index=True)
    source = Column(String(120), nullable=False, default="Company CSV Upload")
    review_date = Column(String(64), nullable=True)
    is_valid = Column(Boolean, nullable=False, default=True, index=True)
    invalid_reason = Column(String(255), nullable=True)
    is_exact_duplicate = Column(Boolean, nullable=False, default=False, index=True)
    duplicate_of_review_id = Column(Integer, ForeignKey("reviews.id", ondelete="SET NULL"), nullable=True)
    occurrence_count = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="reviews")
    uploaded_file = relationship("UploadedFile", back_populates="reviews")
    sentiment_result = relationship("SentimentResult", back_populates="review", uselist=False, cascade="all, delete-orphan")
    group_links = relationship("GroupReview", back_populates="review", cascade="all, delete-orphan")


class SentimentResult(Base):
    __tablename__ = "sentiment_results"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), unique=True, nullable=False)
    sentiment = Column(String(24), nullable=False, index=True)  # positive | negative | neutral
    confidence = Column(Float, nullable=False, default=0.0)
    is_mixed = Column(Boolean, nullable=False, default=False)
    aspects_json = Column(JSON, nullable=False, default=list)  # [{aspect, sentiment, confidence}]
    model_version = Column(String(200), nullable=False, default="pretrained")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    review = relationship("Review", back_populates="sentiment_result")


class FeedbackGroup(Base):
    __tablename__ = "feedback_groups"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    topic = Column(String(150), nullable=False, index=True)
    sentiment = Column(String(24), nullable=False, index=True)
    common_summary = Column(Text, nullable=False)
    mention_count = Column(Integer, nullable=False, default=0)
    distinct_customer_count = Column(Integer, nullable=False, default=0)
    is_semantic_cluster = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="feedback_groups")
    group_reviews = relationship("GroupReview", back_populates="group", cascade="all, delete-orphan")


class GroupReview(Base):
    __tablename__ = "group_reviews"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("feedback_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    similarity_score = Column(Float, nullable=False, default=1.0)

    group = relationship("FeedbackGroup", back_populates="group_reviews")
    review = relationship("Review", back_populates="group_links")


class AISummary(Base):
    __tablename__ = "ai_summaries"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), unique=True, nullable=False)
    overall_summary = Column(Text, nullable=False)
    positive_highlights_json = Column(JSON, nullable=False, default=list)
    negative_highlights_json = Column(JSON, nullable=False, default=list)
    neutral_highlights_json = Column(JSON, nullable=False, default=list)
    provider_used = Column(String(64), nullable=False, default="fallback")
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="ai_summary")


class ProductInsight(Base):
    __tablename__ = "product_insights"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), unique=True, nullable=False)
    total_reviews = Column(Integer, nullable=False, default=0)
    valid_reviews = Column(Integer, nullable=False, default=0)
    unique_reviews = Column(Integer, nullable=False, default=0)
    exact_duplicates = Column(Integer, nullable=False, default=0)
    invalid_records = Column(Integer, nullable=False, default=0)
    distinct_customers = Column(Integer, nullable=False, default=0)
    positive_count = Column(Integer, nullable=False, default=0)
    negative_count = Column(Integer, nullable=False, default=0)
    neutral_count = Column(Integer, nullable=False, default=0)
    mixed_count = Column(Integer, nullable=False, default=0)
    aspect_breakdown_json = Column(JSON, nullable=False, default=dict)
    top_issues_json = Column(JSON, nullable=False, default=list)
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="product_insight")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    topic = Column(String(150), nullable=False)
    priority = Column(String(32), nullable=False, default="medium")  # high | medium | low
    recommendation_text = Column(Text, nullable=False)
    evidence_mentions = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="recommendations")


class SavedProduct(Base):
    __tablename__ = "saved_products"
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_user_saved_product"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="saved_products")
    product = relationship("Product", back_populates="saved_by")


class ProductRequest(Base):
    __tablename__ = "product_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_name = Column(String(255), nullable=False)
    brand = Column(String(120), nullable=True)
    category = Column(String(120), nullable=True)
    product_link = Column(String(1000), nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="pending")  # pending | approved | rejected
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="product_requests")


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(120), unique=True, index=True, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="pending")  # pending | running | completed | failed
    stage = Column(String(120), nullable=False, default="Queued")
    progress = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    product = relationship("Product", back_populates="analysis_jobs")
