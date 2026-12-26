"""Localized live product search through SerpApi's Google Shopping engines."""

import json
import re
import threading
import time
from copy import deepcopy
from contextvars import ContextVar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from fastapi import HTTPException, status

from app.config import get_settings
from app.services.live_feedback_service import trusted_offers
from app.services.mobile_product_service import is_mobile_phone

SERPAPI_URL = "https://serpapi.com/search.json"
fresh_provider_request = ContextVar("fresh_provider_request", default=False)
_response_cache = {}
_response_cache_lock = threading.Lock()
_SEARCH_CACHE_SECONDS = 300
_DETAIL_CACHE_SECONDS = 900


def _cached_response(key: tuple, ttl: int, loader):
    now = time.monotonic()
    with _response_cache_lock:
        entry = _response_cache.get(key)
        if entry and now - entry[0] < ttl:
            return deepcopy(entry[1])
    value = loader()
    with _response_cache_lock:
        _response_cache[key] = (time.monotonic(), deepcopy(value))
        if len(_response_cache) > 512:
            expired = [cache_key for cache_key, (created, _) in _response_cache.items()
                       if time.monotonic() - created > _DETAIL_CACHE_SECONDS]
            for cache_key in expired:
                _response_cache.pop(cache_key, None)
            while len(_response_cache) > 512:
                _response_cache.pop(next(iter(_response_cache)))
    return value


def _request_provider(params: dict) -> dict:
    api_key = get_settings().SERPAPI_API_KEY.strip()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live product search is not configured. Add SERPAPI_API_KEY to the project's .env file.",
        )

    query = {**params, "api_key": api_key, "output": "json"}
    if fresh_provider_request.get():
        query["no_cache"] = "true"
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


def _normalize_reviews(items: list) -> list:
    reviews = []
    for review in items:
        if not isinstance(review, dict):
            continue
        text = review.get("text") or review.get("snippet") or review.get("title")
        if not isinstance(text, str) or not text.strip():
            continue
        reviews.append({
            "title": review.get("title"),
            "text": text.strip(),
            "rating": review.get("rating"),
            "author": review.get("user_name") or review.get("author"),
            "date": review.get("date"),
            "source": review.get("source"),
            "url": review.get("link") or review.get("url"),
        })
    return reviews


def _live_review_page(product: dict, page_token: str | None, country: str, language: str) -> tuple[list, str | None, str | None]:
    reviews = _normalize_reviews(product.get("user_reviews") or [])
    token = page_token or product.get("page_token")
    next_token = product.get("reviews_next_page_token")
    # The immersive endpoint can return reviews when the product response omits them.
    if not reviews and token:
        try:
            data = _request_provider({
                "engine": "google_immersive_product", "page_token": token,
                "gl": country, "hl": language,
            }).get("product_results") or {}
            reviews.extend(_normalize_reviews(data.get("user_reviews") or []))
            next_token = data.get("reviews_next_page_token")
        except HTTPException:
            pass
    return _unique_reviews(reviews), token, next_token


def _unique_reviews(reviews: list) -> list:
    unique = {}
    for review in reviews:
        key = (review["text"], review["author"], review["date"])
        unique.setdefault(key, review)
    return list(unique.values())


def next_review_page(token: str, cursor: str, country: str, language: str) -> tuple[list, str | None]:
    data = _request_provider({
        "engine": "google_immersive_product", "page_token": token,
        "next_page_token": cursor, "gl": _safe_country(country), "hl": language,
    }).get("product_results") or {}
    next_cursor = data.get("reviews_next_page_token")
    return _unique_reviews(_normalize_reviews(data.get("user_reviews") or [])), next_cursor if next_cursor != cursor else None


def _live_stores(product: dict, token: str | None, country: str, language: str) -> list:
    stores = list(product.get("stores") or [])
    cursor = product.get("stores_next_page_token")
    if token and not cursor:
        try:
            expanded = _request_provider({
                "engine": "google_immersive_product", "page_token": token,
                "more_stores": "true", "gl": country, "hl": language,
            }).get("product_results") or {}
            stores.extend(expanded.get("stores") or [])
            cursor = expanded.get("stores_next_page_token")
        except HTTPException:
            pass
    seen = set()
    for _ in range(5):
        if not token or not cursor or cursor in seen:
            break
        seen.add(cursor)
        try:
            data = _request_provider({
                "engine": "google_immersive_product", "page_token": token,
                "next_page_token": cursor, "more_stores": "true", "gl": country, "hl": language,
            }).get("product_results") or {}
        except HTTPException:
            break
        stores.extend(data.get("stores") or [])
        cursor = data.get("stores_next_page_token")
    unique = {store.get("link"): store for store in stores if isinstance(store, dict) and store.get("link")}
    return trusted_offers(list(unique.values()))


def _retailer_links(title: str, stores: list, country: str, language: str) -> list:
    model = _phone_model(title)
    if not model or country != "in":
        return []
    family, number, suffix = model.split(":")
    prefix = {"0": "Samsung Galaxy", "1": "iPhone", "2": "Google Pixel", "3": "OnePlus"}[family]
    model_name = f"{prefix} {number}" + (f" {suffix}" if suffix else "")
    official = {"0": "samsung.com/in", "1": "apple.com/in", "2": "store.google.com/in", "3": "oneplus.in"}[family]
    known = {store["platform_domain"] for store in stores}
    links = []
    queries = [f"{model_name} buy India Amazon Flipkart", f"{model_name} buy site:{official}"]
    for query in queries:
        try:
            data = _request_provider({
                "engine": "google", "q": query, "gl": country, "hl": language, "num": 20,
            })
        except HTTPException:
            continue
        for result in data.get("organic_results") or []:
            name = result.get("title") or ""
            url = result.get("link") or ""
            if _phone_model(name) != model:
                continue
            offers = trusted_offers([{"name": name, "link": url}])
            if not offers:
                continue
            domain = offers[0]["platform_domain"]
            path = urlparse(url).path.lower()
            if domain in known:
                continue
            if domain == "amazon.in" and "/dp/" not in path and "/gp/product/" not in path:
                continue
            if domain == "flipkart.com" and "/p/" not in path:
                continue
            known.add(domain)
            links.append({"name": name, "link": url, "platform_domain": domain})
    return links


def retailer_feedback(title: str, country: str, language: str) -> list:
    """Find publicly indexed retailer excerpts, with links to their sources."""
    model = _phone_model(title)
    query_name = title.split("(")[0].split("|")[0].strip()[:90]
    groups = []
    for label, domain in (("Amazon", "amazon.in"), ("Flipkart", "flipkart.com")):
        groups.append((label, domain))
    official = {
        "samsung": "samsung.com", "iphone": "apple.com", "pixel": "store.google.com",
        "oneplus": "oneplus.in", "xiaomi": "mi.com", "redmi": "mi.com",
        "motorola": "motorola.in", "nothing": "nothing.tech", "vivo": "vivo.com",
        "oppo": "oppo.com", "realme": "realme.com",
    }
    for brand, domain in official.items():
        if brand in query_name.lower():
            groups.append(("Official website", domain))
            break
    results = []
    seen = set()
    for label, domain in groups:
        try:
            data = _request_provider({
                "engine": "google", "q": f'site:{domain} "{query_name}" customer reviews',
                "gl": country, "hl": language, "num": 10,
            })
        except HTTPException:
            continue
        for entry in data.get("organic_results") or []:
            link = entry.get("link") or ""
            host = (urlparse(link).hostname or "").lower()
            if not (host == domain or host.endswith("." + domain)) or link in seen:
                continue
            name = entry.get("title") or ""
            if model and _phone_model(name) != model:
                continue
            snippet = entry.get("snippet") or ""
            if not snippet or not re.search(r"review|battery|camera|display|performance|heating|charging", snippet, re.I):
                continue
            seen.add(link)
            results.append({"title": name, "text": snippet, "source": label, "url": link,
                            "kind": "search_excerpt"})
            if sum(r["source"] == label for r in results) >= 3:
                break
    return results


def google_feedback_excerpts(title: str, country: str, language: str) -> list:
    """Return attributed public Google search excerpts when review text is unavailable."""
    model = _phone_model(title)
    query = title.split("(")[0].split("|")[0].strip()[:90]
    data = _request_provider({
        "engine": "google", "q": f'"{query}" mobile user reviews',
        "gl": _safe_country(country), "hl": language, "num": 10,
    })
    results = []
    for entry in data.get("organic_results") or []:
        name = entry.get("title") or ""
        snippet = entry.get("snippet") or ""
        link = entry.get("link") or ""
        if model and _phone_model(name) != model:
            continue
        if not model and query.lower() not in name.lower():
            continue
        if urlparse(link).scheme != "https" or not snippet:
            continue
        results.append({"title": name, "text": snippet, "url": link, "source": "Google Search", "kind": "search_excerpt"})
    return results


def _phone_model(title: str) -> str | None:
    """Identify a model conservatively so reviews never cross model families."""
    title = (title or "").lower()
    patterns = (
        r"\b(?:samsung\s+(?:galaxy\s+)?|galaxy\s+)([samfz]\d{1,3})(?:\s*(ultra|plus|edge|fe|pro|\+))?(?![a-z0-9+])",
        r"\biphone\s+(\d{1,2})(?:\s*(pro\s+max|pro|plus|mini|e))?\b",
        r"\b(?:google\s+)?pixel\s+(\d{1,2})(?:\s*(pro\s+xl|pro\s+fold|pro|a|fold))?\b",
        r"\boneplus\s+(\d{1,2})(?:\s*(pro|r|s|t))?\b",
    )
    for family, pattern in enumerate(patterns):
        match = re.search(pattern, title)
        if match:
            suffix = (match.group(2) or "").replace(" ", "")
            return f"{family}:{match.group(1)}:{'plus' if suffix == '+' else suffix}"
    return None


def _same_model_reviews(title: str, country: str, language: str) -> tuple[list, str | None, str | None, str | None]:
    def review_model(name):
        known = _phone_model(name)
        if known:
            return known
        # Match other brands conservatively using the full model name.
        base = re.split(r"[|(]", (name or "").lower(), maxsplit=1)[0]
        base = re.sub(r"\b\d+\s*(?:gb|tb)\b", "", base)
        base = re.sub(r"\b(?:5g|4g)\b", "", base)
        base = " ".join(re.findall(r"[a-z0-9+]+", base))
        return "other:" + base if len(base.split()) >= 2 else None

    model = review_model(title)
    if not model:
        return [], None, None, None
    try:
        results = search_live_products(title.split("(")[0].strip()[:70] + " reviews", country, language)["results"]
    except HTTPException:
        return [], None, None, None
    attempts = 0
    seen_tokens = set()
    for item in results:
        token = item.get("page_token")
        if attempts >= 3:
            break
        if not token or token in seen_tokens or not item.get("review_count") or review_model(item.get("title")) != model:
            continue
        seen_tokens.add(token)
        attempts += 1
        try:
            data = _request_provider({
                "engine": "google_product", "page_token": token,
                "offer_view": "true", "gl": country, "hl": language,
            }).get("product_results") or {}
            if review_model(data.get("title")) != model:
                continue
            reviews, review_token, cursor = _live_review_page(data, token, country, language)
            if reviews:
                return reviews, data.get("title") or item["title"], review_token, cursor
        except HTTPException:
            pass
    return [], None, None, None


def search_live_products(q: str, country: str, language: str) -> dict:
    country = _safe_country(country)
    normalized_query = " ".join(q.lower().split())
    cache_key = ("search", normalized_query, country, language.lower())
    if not fresh_provider_request.get():
        return _cached_response(cache_key, _SEARCH_CACHE_SECONDS,
                                lambda: _search_live_products_uncached(q, country, language))
    return _search_live_products_uncached(q, country, language)


def _search_live_products_uncached(q: str, country: str, language: str) -> dict:
    payload = _request_provider(
        {
            "engine": "google_shopping",
            "q": f"{q} mobile phone",
            "gl": country,
            "hl": language,
            "num": 20,
        }
    )

    results = []
    for item in payload.get("shopping_results", []):
        product_id = str(item.get("product_id") or "").strip()
        title = str(item.get("title") or "").strip()
        if not product_id or not is_mobile_phone(title):
            continue
        results.append(
            {
                "product_id": product_id,
                "page_token": item.get("immersive_product_page_token"),
                "title": title,
                "price": item.get("price"),
                "extracted_price": item.get("extracted_price"),
                "rating": item.get("rating"),
                "review_count": item.get("reviews"),
                "merchant": item.get("source"),
                "image_url": item.get("thumbnail"),
                "description": item.get("snippet"),
                "product_url": item.get("product_link") or item.get("link"),
            }
        )

    return {"source": "Google Shopping via SerpApi", "country": country, "results": results}


def specification_rows(value, group=""):
    """Flatten catalog specification groups into displayable name/value rows."""
    rows = []
    if isinstance(value, list):
        for item in value:
            rows.extend(specification_rows(item, group))
    elif isinstance(value, dict):
        name = value.get("title") or value.get("name") or value.get("key")
        detail = value.get("value") or value.get("description")
        children = value.get("items") or value.get("features") or value.get("specifications")
        if children:
            rows.extend(specification_rows(children, str(name or group)))
        elif name and detail is not None:
            rows.append({"title": f"{group} · {name}" if group else str(name), "value": str(detail)})
        else:
            for key, item in value.items():
                if isinstance(item, (str, int, float)):
                    rows.append({"title": f"{group} · {key}" if group else key, "value": str(item)})
                elif isinstance(item, (list, dict)):
                    rows.extend(specification_rows(item, str(key)))
    elif isinstance(value, str) and value.strip():
        rows.append({"title": value, "value": ""})
    return rows


def get_live_product(product_id: str, country: str, language: str, page_token: str | None = None) -> dict:
    country = _safe_country(country)
    cache_key = ("detail", product_id, page_token or "", country, language.lower())
    if not fresh_provider_request.get():
        return _cached_response(cache_key, _DETAIL_CACHE_SECONDS,
                                lambda: _get_live_product_uncached(product_id, country, language, page_token))
    return _get_live_product_uncached(product_id, country, language, page_token)


def _get_live_product_uncached(product_id: str, country: str, language: str, page_token: str | None = None) -> dict:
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
    if not is_mobile_phone(product.get("title")):
        raise HTTPException(status_code=404, detail="This catalog contains mobile phones only.")

    reviews, review_token, review_cursor = _live_review_page(product, page_token, country, language)
    review_listing = None
    if not reviews:
        reviews, review_listing, review_token, review_cursor = _same_model_reviews(product.get("title"), country, language)
    about = product.get("about_the_product") or {}
    stores = _live_stores(product, page_token or product.get("page_token"), country, language)

    return {
        "source": "Google Shopping via SerpApi",
        "country": country,
        "product": {
            "product_id": product.get("product_id") or product_id,
            "title": product.get("title"),
            "brand": product.get("brand"),
            "description": product.get("description") or about.get("description"),
            "rating": product.get("rating"),
            "review_count": product.get("reviews"),
            "price_range": product.get("price_range"),
            "images": product.get("thumbnails") or [],
            "features": specification_rows([
                product.get("features") or [],
                about.get("features") or [],
                product.get("product_attributes") or [],
                product.get("specifications") or [],
            ]),
            "highlights": product.get("highlights") or [],
            "ratings": product.get("ratings") or [],
            "stores": stores,
            "retailer_links": _retailer_links(product.get("title") or "", stores, country, language),
            "reviews": reviews,
            "review_listing": review_listing,
            "review_page_token": review_token if review_cursor else None,
            "reviews_next_page_token": review_cursor if review_token else None,
        },
    }
