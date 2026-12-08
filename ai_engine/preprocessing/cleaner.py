import re
from typing import List

NEGATION_WORDS = {"not", "no", "never", "n't", "nor", "neither", "hardly", "barely", "without"}
CONTRAST_SPLIT_PATTERN = re.compile(
    r"\b(?:but|however|although|though|yet|whereas|while)\b|[;.]",
    flags=re.IGNORECASE,
)


def clean_review_text(text: str) -> str:
    """
    Normalize whitespace and remove URLs/HTML tags while strictly preserving
    negation words ('not', 'never', 'no') and punctuation needed for clause splitting.
    """
    if not text:
        return ""
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", text)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def has_negation(text: str) -> bool:
    """Return True if text contains explicit negation tokens."""
    tokens = re.findall(r"[a-zA-Z']+", text.lower())
    for tok in tokens:
        if tok in NEGATION_WORDS or tok.endswith("n't"):
            return True
    return False


def split_into_clauses(text: str) -> List[str]:
    """Split a review into clauses for aspect-based sentiment extraction."""
    cleaned = clean_review_text(text)
    if not cleaned:
        return []
    parts = CONTRAST_SPLIT_PATTERN.split(cleaned)
    clauses = [p.strip(" ,") for p in parts if p and len(p.strip(" ,")) >= 3]
    return clauses or [cleaned]
