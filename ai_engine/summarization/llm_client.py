import json
import logging
import os
import re
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


def _extract_json_block(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    return json.loads(cleaned)


def _deterministic_fallback(
    product_name: str,
    metrics: Dict[str, Any],
    groups: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Grounded extractive fallback used when API key is missing or quota/network fails."""
    pos_groups = [g for g in groups if g["sentiment"] == "positive"][:4]
    neg_groups = [g for g in groups if g["sentiment"] == "negative"][:5]
    neu_groups = [g for g in groups if g["sentiment"] == "neutral"][:4]

    pos_highlights = [f"{g['topic']} ({g['mention_count']} mentions)" for g in pos_groups]
    neg_highlights = [f"{g['topic']} ({g['mention_count']} mentions)" for g in neg_groups]
    neu_highlights = [f"{g['topic']} ({g['mention_count']} mentions)" for g in neu_groups]

    valid = metrics.get("valid_reviews", 0)
    pos_pct = metrics.get("positive_pct", 0.0)
    neg_pct = metrics.get("negative_pct", 0.0)
    neu_pct = metrics.get("neutral_pct", 0.0)

    top_pos_text = ", ".join(g["topic"] for g in pos_groups[:2]) or "overall usability"
    top_neg_text = ", ".join(g["topic"] for g in neg_groups[:2]) or "minor defects"

    overall_summary = (
        f"Across {valid} valid reviews for {product_name}, {pos_pct}% are positive, "
        f"{neg_pct}% are negative, and {neu_pct}% are neutral/mixed. "
        f"Customers appreciate {top_pos_text}, while {top_neg_text} represent the primary areas needing attention."
    )

    recommendations = []
    for g in neg_groups[:5]:
        mentions = g["mention_count"]
        priority = "high" if mentions >= max(5, int(valid * 0.1)) else "medium"
        recommendations.append(
            {
                "topic": g["topic"],
                "priority": priority,
                "recommendation_text": (
                    f"Customers reported {mentions} negative mentions regarding {g['topic']} "
                    f"(across {g['distinct_customer_count']} distinct customers). "
                    f"Investigate root causes and prioritize {g['topic'].lower()} improvements in the next release."
                ),
                "evidence_mentions": mentions,
            }
        )

    if not recommendations and valid > 0:
        recommendations.append(
            {
                "topic": "Overall Experience",
                "priority": "low",
                "recommendation_text": (
                    f"Sentiment across {valid} valid reviews is predominantly positive ({pos_pct}%). "
                    "Continue monitoring recurring feature requests to sustain customer satisfaction."
                ),
                "evidence_mentions": valid,
            }
        )

    return {
        "overall_summary": overall_summary,
        "positive_highlights": pos_highlights,
        "negative_highlights": neg_highlights,
        "neutral_highlights": neu_highlights,
        "group_summaries": {},
        "recommendations": recommendations,
        "provider_used": "grounded-fallback",
    }


def generate_grounded_insights(
    product_name: str,
    metrics: Dict[str, Any],
    groups: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Generate grounded AI summaries and company recommendations using Gemini (default),
    OpenAI (optional), or deterministic grounded fallback.
    """
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    top_groups_payload = [
        {
            "group_index": idx,
            "topic": g["topic"],
            "sentiment": g["sentiment"],
            "mention_count": g["mention_count"],
            "distinct_customer_count": g["distinct_customer_count"],
            "sample_reviews": g.get("sample_texts", [])[:3],
        }
        for idx, g in enumerate(groups[:15])
    ]

    prompt = (
        "You are a product feedback intelligence analyst.\n"
        "STRICT GROUNDING RULES:\n"
        "1. Only use the verified counts, metrics, and sample customer quotes provided below.\n"
        "2. Do NOT invent new statistics, percentages, or complaints.\n"
        "3. Return strictly valid JSON with keys:\n"
        '   "overall_summary": string (2-3 concise sentences),\n'
        '   "positive_highlights": list of short strings (max 4),\n'
        '   "negative_highlights": list of short strings (max 4),\n'
        '   "neutral_highlights": list of short strings (max 3),\n'
        '   "group_summaries": object mapping string(group_index) to a concise 1-sentence summary,\n'
        '   "recommendations": list of objects { "topic": str, "priority": "high"|"medium"|"low", '
        '"recommendation_text": str, "evidence_mentions": int }.\n\n'
        f"PRODUCT: {product_name}\n"
        f"VERIFIED METRICS: {json.dumps(metrics)}\n"
        f"VERIFIED FEEDBACK CLUSTERS: {json.dumps(top_groups_payload)}\n"
    )

    if provider == "gemini" and gemini_key:
        try:
            from google import genai

            client = genai.Client(api_key=gemini_key)
            model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={"response_mime_type": "application/json"},
            )
            parsed = _extract_json_block(response.text or "")
            parsed["provider_used"] = f"gemini:{model_name}"
            return parsed
        except Exception as exc:
            logger.warning("Gemini API failed (%s); falling back to grounded extractive summary.", exc)

    elif provider == "openai" and openai_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=openai_key)
            model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            parsed = _extract_json_block(response.choices[0].message.content or "")
            parsed["provider_used"] = f"openai:{model_name}"
            return parsed
        except Exception as exc:
            logger.warning("OpenAI API failed (%s); falling back to grounded extractive summary.", exc)

    return _deterministic_fallback(product_name, metrics, groups)
