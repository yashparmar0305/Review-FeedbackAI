"""Summarize the review samples returned for a live mobile listing."""
import re
from urllib.parse import urlparse

from ai_engine.sentiment.analyzer import ASPECT_KEYWORDS, SentimentAspectAnalyzer
from ai_engine.summarization.llm_client import generate_grounded_insights

TRUSTED_DOMAINS = {
    "amazon.in", "flipkart.com", "croma.com", "reliancedigital.in",
    "vijaysales.com", "apple.com", "samsung.com", "store.google.com",
    "oneplus.in", "mi.com", "motorola.in", "nothing.tech", "vivo.com",
    "oppo.com", "realme.com",
}
_analyzer = SentimentAspectAnalyzer()


def trusted_offers(stores: list) -> list:
    offers = []
    for store in stores:
        if not isinstance(store, dict):
            continue
        link = store.get("link") or store.get("product_link") or store.get("url") or ""
        parsed = urlparse(link)
        host = (parsed.hostname or "").lower()
        domain = next((d for d in TRUSTED_DOMAINS if host == d or host.endswith("." + d)), None)
        if parsed.scheme != "https" or not domain:
            continue
        price = store.get("extracted_price")
        if not isinstance(price, (int, float)):
            match = re.search(r"[\d,]+(?:\.\d+)?", str(store.get("price") or ""))
            price = float(match.group().replace(",", "")) if match else None
        offers.append({**store, "link": link, "platform_domain": domain, "numeric_price": price})
    return sorted(offers, key=lambda offer: offer["numeric_price"] or float("inf"))


def analyze_live_reviews(product_name: str, reviews: list) -> dict:
    counts = {"positive": 0, "negative": 0, "neutral": 0}
    topics = {}
    annotated = []
    for review in reviews:
        text = str(review.get("text") or "").strip()
        if not text:
            continue
        clauses = re.split(r"[.!?;]|\b(?:but|however|although)\b", text, flags=re.I)
        polarities = set()
        for clause in filter(str.strip, clauses):
            sentiment, _ = _analyzer._rule_predict_one(clause)
            if sentiment in {"positive", "negative"}:
                polarities.add(sentiment)
                for topic, words in ASPECT_KEYWORDS.items():
                    if any(re.search(r"\b" + re.escape(word) + r"\b", clause, re.I) for word in words):
                        group = topics.setdefault((topic, sentiment), [])
                        group.append(clause.strip())
        if len(polarities) == 2:
            sentiment = "neutral"
            tone = "Mixed"
        elif polarities:
            sentiment = next(iter(polarities))
            tone = "Happy" if sentiment == "positive" else "Frustrated"
        else:
            try:
                rating = float(review.get("rating"))
            except (TypeError, ValueError):
                rating = 0
            if 4 <= rating <= 5:
                sentiment, tone = "positive", "Positive"
            elif 0 < rating <= 2:
                sentiment, tone = "negative", "Negative"
            else:
                sentiment, tone = "neutral", "Neutral"
        counts[sentiment] += 1
        annotated.append({**review, "sentiment": sentiment, "tone": tone})

    total = len(annotated)
    metrics = {"valid_reviews": total, **{f"{key}_pct": round(value * 100 / total, 1) if total else 0 for key, value in counts.items()}}
    groups = [
        {"topic": topic, "sentiment": sentiment, "mention_count": len(samples),
         "distinct_customer_count": 0, "sample_texts": samples[:3]}
        for (topic, sentiment), samples in sorted(topics.items(), key=lambda item: -len(item[1]))
    ]
    summary_metrics = {
        **metrics,
        "review_samples": [
            {"sentiment": review["sentiment"], "text": review["text"][:1200]}
            for review in annotated[:40]
        ],
    }
    summary = generate_grounded_insights(product_name, summary_metrics, groups) if total else None
    if summary and summary.get("provider_used") == "grounded-fallback":
        positive_topics = [g["topic"] for g in groups if g["sentiment"] == "positive"]
        negative_topics = [g["topic"] for g in groups if g["sentiment"] == "negative"]
        parts = [f"Of {total} returned review samples, {counts['positive']} were positive, {counts['negative']} negative, and {counts['neutral']} neutral or mixed."]
        if positive_topics:
            parts.append("Positive comments mention " + ", ".join(positive_topics) + ".")
        if negative_topics:
            parts.append("Reported concerns include " + ", ".join(negative_topics) + ".")
        summary["overall_summary"] = " ".join(parts)
    return {"reviews": annotated, "counts": counts, "topics": [
        {"topic": topic, "sentiment": sentiment, "mentions": len(samples), "example": samples[0]}
        for (topic, sentiment), samples in sorted(topics.items(), key=lambda item: -len(item[1]))
    ], "summary": summary}
