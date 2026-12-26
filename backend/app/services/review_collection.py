"""Collect available review pages and cache results for reuse."""
import json
import sqlite3
import threading
import time
from pathlib import Path

from app.services.live_product_service import next_review_page, _unique_reviews

_lock = threading.Lock()
_jobs = {}
_db_path = Path(__file__).resolve().parents[3] / "review_collection_cache.sqlite3"
TTL = 24 * 60 * 60


def _connection():
    db = sqlite3.connect(_db_path, timeout=15)
    db.execute("CREATE TABLE IF NOT EXISTS collections (key TEXT PRIMARY KEY, updated REAL, data TEXT)")
    return db


def _save(key, job):
    with _connection() as db:
        db.execute("INSERT OR REPLACE INTO collections VALUES (?, ?, ?)", (key, time.time(), json.dumps(job)))


def _cached(key):
    with _connection() as db:
        row = db.execute("SELECT updated, data FROM collections WHERE key = ?", (key,)).fetchone()
    if row and time.time() - row[0] < TTL:
        return json.loads(row[1])
    return None


def collection_key(product_id, country, language):
    return f"{product_id}:{country}:{language}"


def start_collection(product_id, country, language, token, cursor, reviews, limit=150):
    limit = max(100, min(int(limit), 150))
    key = collection_key(product_id, country, language)
    with _lock:
        existing = _jobs.get(key)
        if existing and existing["status"] == "collecting":
            return dict(existing)
        cached = _cached(key)
        if cached and (len(cached["reviews"]) >= limit or cached["status"] == "complete"):
            return cached
        job = {"status": "collecting", "reviews": _unique_reviews(reviews), "pages": 0,
               "limit": limit, "cursor": cursor, "token": token}
        if cached and cached.get("token") == token:
            job.update({"reviews": _unique_reviews(cached["reviews"] + reviews),
                        "cursor": cached.get("cursor"), "pages": cached.get("pages", 0)})
        _jobs[key] = job

    def collect():
        seen = set()
        try:
            while token and job["cursor"] and len(job["reviews"]) < limit and job["pages"] < 250:
                current = job["cursor"]
                if current in seen:
                    job["cursor"] = None
                    break
                seen.add(current)
                page, following = next_review_page(token, current, country, language)
                with _lock:
                    job["reviews"] = _unique_reviews(job["reviews"] + page)[:limit]
                    job["cursor"] = following
                    job["pages"] += 1
            with _lock:
                job["status"] = "complete" if not job["cursor"] else "limit_reached"
                _save(key, job)
        except Exception:
            with _lock:
                job["status"] = "paused"
                _save(key, job)

    threading.Thread(target=collect, daemon=True).start()
    with _lock:
        return dict(job)


def collection_status(product_id, country, language):
    key = collection_key(product_id, country, language)
    with _lock:
        job = _jobs.get(key) or _cached(key)
        return dict(job) if job else None
