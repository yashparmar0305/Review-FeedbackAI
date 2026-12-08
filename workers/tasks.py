import logging
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from ai_engine.clustering.grouper import group_reviews_semantically  # noqa: E402
from ai_engine.embeddings.embedder import ReviewEmbedder  # noqa: E402
from ai_engine.preprocessing.cleaner import clean_review_text  # noqa: E402
from ai_engine.sentiment.analyzer import SentimentAspectAnalyzer  # noqa: E402
from ai_engine.summarization.llm_client import generate_grounded_insights  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models.models import (  # noqa: E402
    AISummary,
    AnalysisJob,
    FeedbackGroup,
    GroupReview,
    Product,
    ProductInsight,
    Recommendation,
    Review,
    SentimentResult,
    UploadedFile,
)
from workers.celery_app import celery_app  # noqa: E402

logger = logging.getLogger(__name__)

_sentiment_analyzer = SentimentAspectAnalyzer()
_embedder = ReviewEmbedder()


def _update_job(db, job_id: str, status: str, stage: str, progress: int, error: str = None) -> None:
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    if job:
        job.status = status
        job.stage = stage
        job.progress = progress
        job.error_message = error
        db.commit()


def run_analysis_pipeline(product_id: int, job_id: str) -> Dict[str, Any]:
    """Execute end-to-end AI analysis for all valid reviews of a product and persist results."""
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            _update_job(db, job_id, "failed", "Product not found", 100, "Product does not exist")
            return {"status": "failed", "reason": "Product not found"}

        _update_job(db, job_id, "running", "Loading valid reviews & preprocessing", 15)

        all_reviews = db.query(Review).filter(Review.product_id == product_id).all()
        valid_reviews = [r for r in all_reviews if r.is_valid]
        rep_reviews = [r for r in valid_reviews if not r.is_exact_duplicate]
        dup_reviews = [r for r in valid_reviews if r.is_exact_duplicate]
        invalid_reviews = [r for r in all_reviews if not r.is_valid]

        if not rep_reviews:
            _update_job(db, job_id, "failed", "No valid reviews to analyze", 100, "Upload valid reviews first.")
            return {"status": "failed", "reason": "No valid reviews"}

        # Map duplicate customer IDs back to representative review ID
        rep_customer_ids: Dict[int, set] = defaultdict(set)
        rep_by_id: Dict[int, Review] = {}
        for rep in rep_reviews:
            rep_by_id[rep.id] = rep
            if rep.external_customer_id:
                rep_customer_ids[rep.id].add(rep.external_customer_id)
        for dup in dup_reviews:
            if dup.duplicate_of_review_id and dup.external_customer_id:
                rep_customer_ids[dup.duplicate_of_review_id].add(dup.external_customer_id)

        # Stage 2: Sentiment & Aspect analysis on representative reviews
        _update_job(db, job_id, "running", "Running Sentiment & Aspect AI model", 35)
        rep_texts = [clean_review_text(r.original_text) for r in rep_reviews]
        sentiment_outputs = _sentiment_analyzer.analyze_reviews(rep_texts, batch_size=32)

        # Clear previous sentiment results for this product's reviews before saving fresh pass
        valid_ids = [r.id for r in valid_reviews]
        if valid_ids:
            db.query(SentimentResult).filter(SentimentResult.review_id.in_(valid_ids)).delete(
                synchronize_session=False
            )
            db.flush()

        rep_sentiment_map: Dict[int, Dict[str, Any]] = {}
        for rep, res in zip(rep_reviews, sentiment_outputs):
            rep.cleaned_text = clean_review_text(rep.original_text)
            rep_sentiment_map[rep.id] = res
            db.add(
                SentimentResult(
                    review_id=rep.id,
                    sentiment=res["sentiment"],
                    confidence=res["confidence"],
                    is_mixed=res["is_mixed"],
                    aspects_json=res["aspects"],
                    model_version=res["model_version"],
                )
            )

        # Propagate representative sentiment to exact-duplicate child rows for complete traceability
        for dup in dup_reviews:
            parent_res = rep_sentiment_map.get(dup.duplicate_of_review_id)
            if parent_res:
                db.add(
                    SentimentResult(
                        review_id=dup.id,
                        sentiment=parent_res["sentiment"],
                        confidence=parent_res["confidence"],
                        is_mixed=parent_res["is_mixed"],
                        aspects_json=parent_res["aspects"],
                        model_version=parent_res["model_version"],
                    )
                )
        db.flush()

        # Stage 3: Embeddings & Semantic Grouping
        _update_job(db, job_id, "running", "Generating embeddings & semantic clusters", 60)
        embeddings = _embedder.encode(rep_texts, batch_size=64)

        cluster_inputs = [
            {
                "id": rep.id,
                "original_text": rep.original_text,
                "cleaned_text": rep.cleaned_text or rep_texts[idx],
                "occurrence_count": rep.occurrence_count,
                "sentiment": rep_sentiment_map[rep.id]["sentiment"],
                "aspects": rep_sentiment_map[rep.id]["aspects"],
                "customer_ids": list(rep_customer_ids.get(rep.id, set())),
            }
            for idx, rep in enumerate(rep_reviews)
        ]
        groups = group_reviews_semantically(cluster_inputs, embeddings)

        # Stage 4: Compute Metrics & Grounded LLM Summaries
        _update_job(db, job_id, "running", "Generating grounded AI summaries & recommendations", 80)

        pos_count = 0
        neg_count = 0
        neu_count = 0
        mixed_count = 0
        aspect_breakdown: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"positive": 0, "negative": 0, "neutral": 0, "total": 0}
        )

        # Count across all valid reviews (using occurrence_count on representative reviews == valid reviews)
        for rep in rep_reviews:
            res = rep_sentiment_map[rep.id]
            weight = rep.occurrence_count
            if res["sentiment"] == "positive":
                pos_count += weight
            elif res["sentiment"] == "negative":
                neg_count += weight
            else:
                neu_count += weight
            if res["is_mixed"]:
                mixed_count += weight
            for asp in res["aspects"]:
                asp_name = asp["aspect"]
                asp_sent = asp["sentiment"]
                aspect_breakdown[asp_name][asp_sent] += weight
                aspect_breakdown[asp_name]["total"] += weight

        valid_total = len(valid_reviews)
        distinct_customers = len({r.external_customer_id for r in valid_reviews if r.external_customer_id})

        top_issues = [
            {"topic": g["topic"], "mentions": g["mention_count"], "distinct_customers": g["distinct_customer_count"]}
            for g in groups
            if g["sentiment"] == "negative"
        ][:8]

        denom = valid_total or 1
        metrics_payload = {
            "total_reviews": len(all_reviews),
            "valid_reviews": valid_total,
            "unique_reviews": len(rep_reviews),
            "exact_duplicates": len(dup_reviews),
            "invalid_records": len(invalid_reviews),
            "distinct_customers": distinct_customers,
            "positive_count": pos_count,
            "negative_count": neg_count,
            "neutral_count": neu_count,
            "mixed_count": mixed_count,
            "positive_pct": round((pos_count / denom) * 100, 2),
            "negative_pct": round((neg_count / denom) * 100, 2),
            "neutral_pct": round((neu_count / denom) * 100, 2),
        }

        llm_output = generate_grounded_insights(
            product_name=product.name,
            metrics=metrics_payload,
            groups=groups,
        )

        # Replace previous groups, insights, summaries, recommendations for product
        db.query(FeedbackGroup).filter(FeedbackGroup.product_id == product_id).delete(
            synchronize_session=False
        )
        db.query(Recommendation).filter(Recommendation.product_id == product_id).delete(
            synchronize_session=False
        )
        db.query(AISummary).filter(AISummary.product_id == product_id).delete(
            synchronize_session=False
        )
        db.query(ProductInsight).filter(ProductInsight.product_id == product_id).delete(
            synchronize_session=False
        )
        db.flush()

        group_summary_overrides = llm_output.get("group_summaries") or {}
        for idx, g in enumerate(groups):
            summary_text = group_summary_overrides.get(str(idx)) or g["common_summary"]
            fg = FeedbackGroup(
                product_id=product_id,
                topic=g["topic"],
                sentiment=g["sentiment"],
                common_summary=summary_text,
                mention_count=g["mention_count"],
                distinct_customer_count=g["distinct_customer_count"],
                is_semantic_cluster=g["is_semantic_cluster"],
            )
            db.add(fg)
            db.flush()
            for mem in g["members"]:
                db.add(
                    GroupReview(
                        group_id=fg.id,
                        review_id=mem["review_id"],
                        similarity_score=mem["similarity_score"],
                    )
                )

        db.add(
            AISummary(
                product_id=product_id,
                overall_summary=llm_output.get("overall_summary", ""),
                positive_highlights_json=llm_output.get("positive_highlights", []),
                negative_highlights_json=llm_output.get("negative_highlights", []),
                neutral_highlights_json=llm_output.get("neutral_highlights", []),
                provider_used=llm_output.get("provider_used", "fallback"),
            )
        )

        db.add(
            ProductInsight(
                product_id=product_id,
                total_reviews=len(all_reviews),
                valid_reviews=valid_total,
                unique_reviews=len(rep_reviews),
                exact_duplicates=len(dup_reviews),
                invalid_records=len(invalid_reviews),
                distinct_customers=distinct_customers,
                positive_count=pos_count,
                negative_count=neg_count,
                neutral_count=neu_count,
                mixed_count=mixed_count,
                aspect_breakdown_json=dict(aspect_breakdown),
                top_issues_json=top_issues,
            )
        )

        for rec in llm_output.get("recommendations", []):
            db.add(
                Recommendation(
                    product_id=product_id,
                    topic=str(rec.get("topic", "General"))[:150],
                    priority=str(rec.get("priority", "medium")).lower(),
                    recommendation_text=str(rec.get("recommendation_text", "")),
                    evidence_mentions=int(rec.get("evidence_mentions", 0)),
                )
            )

        db.query(UploadedFile).filter(UploadedFile.product_id == product_id).update(
            {"status": "completed"}, synchronize_session=False
        )
        db.commit()

        _update_job(db, job_id, "completed", "Analysis complete", 100)
        return {"status": "completed", "product_id": product_id, "valid_reviews": valid_total}
    except Exception as exc:
        logger.exception("Analysis pipeline failed for product %s", product_id)
        db.rollback()
        _update_job(db, job_id, "failed", "Pipeline error", 100, str(exc))
        return {"status": "failed", "error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="workers.tasks.analyze_product_reviews_task")
def analyze_product_reviews_task(product_id: int, job_id: str) -> Dict[str, Any]:
    return run_analysis_pipeline(product_id=product_id, job_id=job_id)
