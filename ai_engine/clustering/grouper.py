import logging
from collections import Counter, defaultdict
from typing import Any, Dict, List

import numpy as np

from ai_engine.preprocessing.cleaner import has_negation

logger = logging.getLogger(__name__)


def _infer_topic(items: List[Dict[str, Any]]) -> str:
    aspect_counts: Counter = Counter()
    for item in items:
        for asp in item.get("aspects", []):
            name = asp.get("aspect")
            if name:
                aspect_counts[name] += item.get("occurrence_count", 1)
    if aspect_counts:
        return aspect_counts.most_common(1)[0][0]

    # Fallback: most frequent meaningful keyword
    stop = {
        "the", "is", "are", "was", "were", "and", "or", "but", "for", "with", "this",
        "that", "very", "too", "phone", "product", "laptop", "device", "quality",
        "really", "good", "bad", "poor", "not", "no", "has", "have", "its", "it",
    }
    words: Counter = Counter()
    for item in items:
        for tok in item.get("cleaned_text", "").lower().split():
            tok_clean = tok.strip(".,!?;:\"'()")
            if len(tok_clean) > 2 and tok_clean not in stop:
                words[tok_clean] += item.get("occurrence_count", 1)
    if words:
        return words.most_common(1)[0][0].title()
    return "General Feedback"


def _cosine_greedy_clusters(
    embeddings: np.ndarray,
    threshold: float = 0.72,
) -> List[int]:
    """Fallback/refinement greedy cosine clustering on normalized vectors."""
    n = len(embeddings)
    labels = [-1] * n
    centroids: List[np.ndarray] = []

    for i in range(n):
        vec = embeddings[i]
        best_cid = -1
        best_sim = threshold
        for cid, cent in enumerate(centroids):
            sim = float(np.dot(vec, cent))
            if sim >= best_sim:
                best_sim = sim
                best_cid = cid
        if best_cid == -1:
            best_cid = len(centroids)
            centroids.append(vec.copy())
        else:
            # Update running centroid and renormalize
            updated = centroids[best_cid] + vec
            norm = np.linalg.norm(updated)
            centroids[best_cid] = updated / norm if norm > 0 else updated
        labels[i] = best_cid
    return labels


def group_reviews_semantically(
    review_items: List[Dict[str, Any]],
    embeddings: np.ndarray,
    similarity_threshold: float = 0.72,
) -> List[Dict[str, Any]]:
    """
    Group semantically similar reviews using HDBSCAN + cosine similarity refinement.
    Polarity-safe: partitions by (sentiment, has_negation) first so opposite meanings
    like 'Battery is excellent' and 'Battery is not excellent' NEVER merge.
    """
    if not review_items:
        return []

    buckets: Dict[tuple, List[int]] = defaultdict(list)
    for idx, item in enumerate(review_items):
        polarity_key = (item.get("sentiment", "neutral"), has_negation(item.get("cleaned_text", "")))
        buckets[polarity_key].append(idx)

    raw_clusters: List[Dict[str, Any]] = []

    for (sentiment, _neg), indices in buckets.items():
        if len(indices) == 1:
            raw_clusters.append({"sentiment": sentiment, "indices": indices, "sims": [1.0]})
            continue

        sub_emb = embeddings[indices]
        labels: List[int]

        if len(indices) >= 6:
            try:
                import hdbscan

                clusterer = hdbscan.HDBSCAN(
                    min_cluster_size=2,
                    min_samples=1,
                    metric="euclidean",
                    cluster_selection_epsilon=0.55,
                )
                labels = list(clusterer.fit_predict(sub_emb))
            except Exception as exc:
                logger.warning("HDBSCAN failed (%s); using cosine clustering.", exc)
                labels = _cosine_greedy_clusters(sub_emb, threshold=similarity_threshold)
        else:
            labels = _cosine_greedy_clusters(sub_emb, threshold=similarity_threshold)

        # Group assigned cluster IDs, and cluster any HDBSCAN noise (-1) via cosine similarity
        by_cid: Dict[int, List[int]] = defaultdict(list)
        noise_indices: List[int] = []
        for local_i, cid in enumerate(labels):
            orig_idx = indices[local_i]
            if cid == -1:
                noise_indices.append(orig_idx)
            else:
                by_cid[cid].append(orig_idx)

        for cluster_indices in by_cid.values():
            cent = np.mean(embeddings[cluster_indices], axis=0)
            norm = np.linalg.norm(cent)
            if norm > 0:
                cent /= norm
            sims = [float(np.dot(embeddings[i], cent)) for i in cluster_indices]
            raw_clusters.append({"sentiment": sentiment, "indices": cluster_indices, "sims": sims})

        if noise_indices:
            noise_emb = embeddings[noise_indices]
            noise_labels = _cosine_greedy_clusters(noise_emb, threshold=similarity_threshold)
            noise_by_cid: Dict[int, List[int]] = defaultdict(list)
            for local_i, cid in enumerate(noise_labels):
                noise_by_cid[cid].append(noise_indices[local_i])
            for cluster_indices in noise_by_cid.values():
                cent = np.mean(embeddings[cluster_indices], axis=0)
                norm = np.linalg.norm(cent)
                if norm > 0:
                    cent /= norm
                sims = [float(np.dot(embeddings[i], cent)) for i in cluster_indices]
                raw_clusters.append({"sentiment": sentiment, "indices": cluster_indices, "sims": sims})

    formatted_groups: List[Dict[str, Any]] = []
    for cl in raw_clusters:
        idxs = cl["indices"]
        sims = cl["sims"]
        members = [review_items[i] for i in idxs]
        topic = _infer_topic(members)
        mention_count = sum(m.get("occurrence_count", 1) for m in members)

        # Distinct customer IDs across representative + exact-duplicate child rows
        customer_ids = set()
        for m in members:
            for cid in m.get("customer_ids", []):
                if cid:
                    customer_ids.add(cid)
        distinct_customers = len(customer_ids) if customer_ids else len(members)

        # Representative summary text (shortest clear sentence or top-occurring review)
        rep = max(members, key=lambda m: m.get("occurrence_count", 1))
        common_summary = (
            f"Customers report {topic.lower()} feedback ({cl['sentiment']}): "
            f"\"{rep['original_text'][:140]}\""
        )

        formatted_groups.append(
            {
                "topic": topic,
                "sentiment": cl["sentiment"],
                "common_summary": common_summary,
                "mention_count": mention_count,
                "distinct_customer_count": distinct_customers,
                "is_semantic_cluster": len(members) > 1 or mention_count > 1,
                "members": [
                    {"review_id": review_items[i]["id"], "similarity_score": round(s, 4)}
                    for i, s in zip(idxs, sims)
                ],
                "sample_texts": [m["original_text"] for m in members[:5]],
            }
        )

    formatted_groups.sort(key=lambda g: g["mention_count"], reverse=True)
    return formatted_groups
