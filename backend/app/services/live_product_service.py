"""Localized live product search through SerpApi's Google Shopping engines."""

import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import HTTPException, status

from app.config import get_settings

SERPAPI_URL = "https://serpapi.com/search.json"


def _request_provider(params: dict) -> dict:
    api_key = get_settings().SERPAPI_API_KEY.strip()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live product search is not configured. Add SERPAPI_API_KEY to the project's .env file.",
        )

    query = {**params, "api_key": api_key, "output": "json"}
    request = Request(
        f"{SERPAPI_URL}?{urlencode(query)}",
        headers={"Accept": "application/json", "User-Agent": "ReviewIQ/1.0"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (401, 403):
            detail = "The live product provider rejected its API key or account access."
        elif exc.code == 429:
            detail = "The live product provider's request limit has been reached. Try again later."
        else:
            detail = "The live product provider could not complete this request."
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail) from exc
    except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach the live product provider. Try again later.",
        ) from exc

    if payload.get("error"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The live product provider returned an error. Check the API key and account quota.",
        )
    return payload


def _safe_country(country: str) -> str:
    country = country.strip().lower()
    if len(country) != 2 or not country.isalpha():
        raise HTTPException(status_code=400, detail="Country must be a two-letter code, such as IN or US.")
    return country


def search_live_products(q: str, country: str, language: str) -> dict:
    country = _safe_country(country)
    payload = _request_provider(
        {
            "engine": "google_shopping",
            "q": q,
            "gl": country,
            "hl": language,
            "num": 20,
        }
    )

    results = []
    for item in payload.get("shopping_results", []):
        product_id = str(item.get("product_id") or "").strip()
        title = str(item.get("title") or "").strip()
        if not product_id or not title:
            continue
        results.append(
            {
                "product_id": product_id,
                "page_token": item.get("immersive_product_page_token"),
                "title": title,
                "price": item.get("price"),
                "rating": item.get("rating"),
                "review_count": item.get("reviews"),
                "merchant": item.get("source"),
                "image_url": item.get("thumbnail"),
                "description": item.get("snippet"),
                "product_url": item.get("product_link") or item.get("link"),
            }
        )

    return {"source": "Google Shopping via SerpApi", "country": country, "results": results}


def get_live_product(product_id: str, country: str, language: str, page_token: str | None = None) -> dict:
    country = _safe_country(country)
    product_query = {"page_token": page_token} if page_token else {"product_id": product_id}
    payload = _request_provider(
        {
            "engine": "google_product",
            **product_query,
            "offer_view": "true",
            "gl": country,
            "hl": language,
        }
    )
    product = payload.get("product_results") or {}
    if not product:
        raise HTTPException(status_code=404, detail="The online catalog returned no details for this product.")

    reviews = []
    for review in product.get("user_reviews", [])[:20]:
        if not isinstance(review, dict):
            continue
        reviews.append(
            {
                "title": review.get("title"),
                "text": review.get("text"),
                "rating": review.get("rating"),
                "author": review.get("user_name"),
                "date": review.get("date"),
                "source": review.get("source"),
                "url": review.get("link"),
            }
        )

    return {
        "source": "Google Shopping via SerpApi",
        "country": country,
        "product": {
            "product_id": product.get("product_id") or product_id,
            "title": product.get("title"),
            "brand": product.get("brand"),
            "description": product.get("description"),
            "rating": product.get("rating"),
            "review_count": product.get("reviews"),
            "price_range": product.get("price_range"),
            "images": product.get("thumbnails") or [],
            "features": product.get("features") or [],
            "highlights": product.get("highlights") or [],
            "ratings": product.get("ratings") or [],
            "stores": product.get("stores") or [],
            "reviews": reviews,
        },
    }
