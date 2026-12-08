import csv
import io
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload

from app.models.models import Product, Review
from app.services.analytics_service import (
    build_product_analytics_payload,
    fetch_groups_with_samples,
    fetch_recommendations,
)


def generate_reviews_csv(db: Session, product: Product) -> str:
    """Export all product reviews and AI sentiment/aspect results to CSV string."""
    rows = (
        db.query(Review)
        .options(joinedload(Review.sentiment_result))
        .filter(Review.product_id == product.id)
        .order_by(Review.id.asc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Review ID",
            "Customer ID",
            "Original Feedback",
            "Valid",
            "Exact Duplicate",
            "Occurrence Count",
            "Sentiment",
            "Confidence",
            "Mixed Review",
            "Detected Aspects",
            "Source",
            "Date",
        ]
    )

    for r in rows:
        sr = r.sentiment_result
        aspects_str = ""
        if sr and sr.aspects_json:
            aspects_str = "; ".join(
                f"{a.get('aspect')}:{a.get('sentiment')}" for a in sr.aspects_json
            )
        writer.writerow(
            [
                r.id,
                r.external_customer_id or "",
                r.original_text,
                "Yes" if r.is_valid else f"No ({r.invalid_reason or 'invalid'})",
                "Yes" if r.is_exact_duplicate else "No",
                r.occurrence_count,
                sr.sentiment if sr else "pending",
                f"{sr.confidence:.2f}" if sr else "",
                "Yes" if (sr and sr.is_mixed) else "No",
                aspects_str,
                r.source,
                r.review_date or "",
            ]
        )

    return output.getvalue()


def generate_analytics_pdf(db: Session, product: Product) -> bytes:
    """Generate a structured PDF report of product feedback intelligence."""
    analytics = build_product_analytics_payload(db, product.id)
    groups = fetch_groups_with_samples(db, product.id)
    recommendations = fetch_recommendations(db, product.id)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#1e3a8a"))
    h2_style = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#1e40af"))
    body_style = styles["Normal"]

    elements: List[Any] = []
    elements.append(Paragraph(f"AI Feedback Intelligence Report: {product.name}", title_style))
    elements.append(Paragraph(f"Brand: {product.brand} | Category: {product.category}", body_style))
    elements.append(Spacer(1, 12))

    # Metrics summary table
    elements.append(Paragraph("1. Feedback Overview & Sentiment Distribution", h2_style))
    metrics_data = [
        ["Metric", "Value"],
        ["Total Uploaded Records", str(analytics["total_reviews"])],
        ["Valid Reviews (Denominator)", str(analytics["valid_reviews"])],
        ["Unique Representative Reviews", str(analytics["unique_reviews"])],
        ["Exact Duplicates Flagged", str(analytics["exact_duplicates"])],
        ["Invalid Records Excluded", str(analytics["invalid_records"])],
        ["Distinct Customers", str(analytics["distinct_customers"])],
        ["Positive", f"{analytics['positive_count']} ({analytics['positive_pct']}%)"],
        ["Negative", f"{analytics['negative_count']} ({analytics['negative_pct']}%)"],
        ["Neutral / Mixed", f"{analytics['neutral_count']} ({analytics['neutral_pct']}%)"],
    ]
    t = Table(metrics_data, colWidths=[240, 240])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]
        )
    )
    elements.append(t)
    elements.append(Spacer(1, 14))

    # AI Summary
    ai_summary = analytics.get("ai_summary")
    if ai_summary:
        elements.append(Paragraph("2. Grounded AI Product Summary", h2_style))
        elements.append(Paragraph(ai_summary.get("overall_summary", ""), body_style))
        elements.append(Spacer(1, 10))

    # Semantic Feedback Groups
    if groups:
        elements.append(Paragraph("3. Top AI-Grouped Feedback Themes", h2_style))
        group_rows = [["Topic", "Sentiment", "Mentions", "Distinct Customers", "Summary"]]
        for g in groups[:10]:
            group_rows.append(
                [
                    Paragraph(str(g["topic"]), body_style),
                    str(g["sentiment"]).title(),
                    str(g["mention_count"]),
                    str(g["distinct_customer_count"]),
                    Paragraph(str(g["common_summary"]), body_style),
                ]
            )
        gt = Table(group_rows, colWidths=[85, 65, 55, 70, 225])
        gt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(gt)
        elements.append(Spacer(1, 14))

    # Recommendations
    if recommendations:
        elements.append(Paragraph("4. AI Business Improvement Recommendations", h2_style))
        for idx, rec in enumerate(recommendations, start=1):
            elements.append(
                Paragraph(
                    f"<b>{idx}. [{rec['priority'].upper()}] {rec['topic']} ({rec['evidence_mentions']} mentions):</b> "
                    f"{rec['recommendation_text']}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 6))

    doc.build(elements)
    return buffer.getvalue()
