from typing import Any, Dict, List

from sqlalchemy.orm import Session, joinedload

from app.models.models import (
    AISummary,
    FeedbackGroup,
    ProductInsight,
    Recommendation,
    Review,
    UploadedFile,
)


def build_product_analytics_payload(db: Session, product_id: int) -> Dict[str, Any]:
    """Assemble analytics response using valid reviews as the percentage denominator."""
    insight = db.query(ProductInsight).filter(ProductInsight.product_id == product_id).first()
    ai_summary = db.query(AISummary).filter(AISummary.product_id == product_id).first()
    uploads = (
        db.query(UploadedFile)
        .filter(UploadedFile.product_id == product_id)
        .order_by(UploadedFile.created_at.desc())
        .all()
    )

    if not insight:
        total_reviews = db.query(Review).filter(Review.product_id == product_id).count()
        valid_reviews = (
            db.query(Review).filter(Review.product_id == product_id, Review.is_valid.is_(True)).count()
        )
        unique_reviews = (
            db.query(Review)
            .filter(
                Review.product_id == product_id,
                Review.is_valid.is_(True),
                Review.is_exact_duplicate.is_(False),
            )
            .count()
        )
        exact_duplicates = (
            db.query(Review)
            .filter(
                Review.product_id == product_id,
                Review.is_valid.is_(True),
                Review.is_exact_duplicate.is_(True),
            )
            .count()
        )
        invalid_records = (
            db.query(Review).filter(Review.product_id == product_id, Review.is_valid.is_(False)).count()
        )
        return {
            "product_id": product_id,
            "total_reviews": total_reviews,
            "valid_reviews": valid_reviews,
            "unique_reviews": unique_reviews,
            "exact_duplicates": exact_duplicates,
            "invalid_records": invalid_records,
            "distinct_customers": 0,
            "positive_count": 0,
            "negative_count": 0,
            "neutral_count": 0,
            "mixed_count": 0,
            "positive_pct": 0.0,
            "negative_pct": 0.0,
            "neutral_pct": 0.0,
            "aspect_breakdown": {},
            "top_issues": [],
            "ai_summary": None,
            "upload_history": [
                {
                    "id": u.id,
                    "filename": u.filename,
                    "total_rows": u.total_rows,
                    "valid_rows": u.valid_rows,
                    "exact_duplicates_count": u.exact_duplicates_count,
                    "invalid_rows_count": u.invalid_rows_count,
                    "status": u.status,
                    "created_at": u.created_at.isoformat(),
                }
                for u in uploads
            ],
        }

    denom = insight.valid_reviews or 1
    pos_pct = round((insight.positive_count / denom) * 100, 2) if insight.valid_reviews else 0.0
    neg_pct = round((insight.negative_count / denom) * 100, 2) if insight.valid_reviews else 0.0
    neu_pct = round((insight.neutral_count / denom) * 100, 2) if insight.valid_reviews else 0.0

    summary_payload = None
    if ai_summary:
        summary_payload = {
            "overall_summary": ai_summary.overall_summary,
            "positive_highlights": ai_summary.positive_highlights_json or [],
            "negative_highlights": ai_summary.negative_highlights_json or [],
            "neutral_highlights": ai_summary.neutral_highlights_json or [],
            "provider_used": ai_summary.provider_used,
            "generated_at": ai_summary.generated_at.isoformat(),
        }

    return {
        "product_id": product_id,
        "total_reviews": insight.total_reviews,
        "valid_reviews": insight.valid_reviews,
        "unique_reviews": insight.unique_reviews,
        "exact_duplicates": insight.exact_duplicates,
        "invalid_records": insight.invalid_records,
        "distinct_customers": insight.distinct_customers,
        "positive_count": insight.positive_count,
        "negative_count": insight.negative_count,
        "neutral_count": insight.neutral_count,
        "mixed_count": insight.mixed_count,
        "positive_pct": pos_pct,
        "negative_pct": neg_pct,
        "neutral_pct": neu_pct,
        "aspect_breakdown": insight.aspect_breakdown_json or {},
        "top_issues": insight.top_issues_json or [],
        "ai_summary": summary_payload,
        "upload_history": [
            {
                "id": u.id,
                "filename": u.filename,
                "total_rows": u.total_rows,
                "valid_rows": u.valid_rows,
                "exact_duplicates_count": u.exact_duplicates_count,
                "invalid_rows_count": u.invalid_rows_count,
                "status": u.status,
                "created_at": u.created_at.isoformat(),
            }
            for u in uploads
        ],
    }


def fetch_groups_with_samples(db: Session, product_id: int) -> List[Dict[str, Any]]:
    groups = (
        db.query(FeedbackGroup)
        .filter(FeedbackGroup.product_id == product_id)
        .order_by(FeedbackGroup.mention_count.desc())
        .all()
    )
    results = []
    for grp in groups:
        samples = []
        for link in grp.group_reviews[:5]:
            rev = link.review
            if rev:
                samples.append(
                    {
                        "id": rev.id,
                        "customer_id": rev.external_customer_id,
                        "original_text": rev.original_text,
                        "occurrence_count": rev.occurrence_count,
                        "similarity_score": round(link.similarity_score, 3),
                    }
                )
        results.append(
            {
                "id": grp.id,
                "topic": grp.topic,
                "sentiment": grp.sentiment,
                "common_summary": grp.common_summary,
                "mention_count": grp.mention_count,
                "distinct_customer_count": grp.distinct_customer_count,
                "is_semantic_cluster": grp.is_semantic_cluster,
                "sample_reviews": samples,
            }
        )
    return results


def fetch_recommendations(db: Session, product_id: int) -> List[Dict[str, Any]]:
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.product_id == product_id)
        .order_by(Recommendation.evidence_mentions.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "topic": r.topic,
            "priority": r.priority,
            "recommendation_text": r.recommendation_text,
            "evidence_mentions": r.evidence_mentions,
        }
        for r in recs
    ]


def fetch_reviews_serialized(
    db: Session,
    product_id: int,
    sentiment: str = "",
    topic: str = "",
    keyword: str = "",
    duplicate_only: bool = False,
    include_invalid: bool = False,
    limit: int = 200,
    offset: int = 0,
) -> Dict[str, Any]:
    query = (
        db.query(Review)
        .options(joinedload(Review.sentiment_result))
        .filter(Review.product_id == product_id)
    )
    if not include_invalid:
        query = query.filter(Review.is_valid.is_(True))
    if duplicate_only:
        query = query.filter(
            (Review.is_exact_duplicate.is_(True)) | (Review.occurrence_count > 1)
        )
    if keyword:
        query = query.filter(Review.original_text.ilike(f"%{keyword.strip()}%"))

    rows = query.order_by(Review.id.asc()).all()
    serialized = []
    for r in rows:
        sr = r.sentiment_result
        rev_sentiment = sr.sentiment if sr else None
        aspects = sr.aspects_json if sr else []
        if sentiment and rev_sentiment != sentiment.lower():
            continue
        if topic:
            topic_l = topic.lower()
            if not any(topic_l in (a.get("aspect", "").lower()) for a in aspects):
                continue
        serialized.append(
            {
                "id": r.id,
                "external_customer_id": r.external_customer_id,
                "original_text": r.original_text,
                "source": r.source,
                "review_date": r.review_date,
                "is_valid": r.is_valid,
                "invalid_reason": r.invalid_reason,
                "is_exact_duplicate": r.is_exact_duplicate,
                "occurrence_count": r.occurrence_count,
                "sentiment": rev_sentiment,
                "confidence": round(sr.confidence, 4) if sr else None,
                "is_mixed": sr.is_mixed if sr else False,
                "aspects": aspects,
            }
        )

    total = len(serialized)
    return {
        "total": total,
        "items": serialized[offset : offset + limit],
    }
