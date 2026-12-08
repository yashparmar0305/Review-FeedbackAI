import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ai_engine.preprocessing.cleaner import clean_review_text, has_negation, split_into_clauses

logger = logging.getLogger(__name__)

ASPECT_KEYWORDS: Dict[str, List[str]] = {
    "Battery": ["battery", "backup", "drain", "drains", "draining", "mah", "screen on time", "sot"],
    "Camera": ["camera", "photo", "photos", "picture", "selfie", "video", "lens", "zoom", "shutter", "low light"],
    "Display": ["display", "screen", "oled", "amoled", "lcd", "brightness", "refresh rate", "120hz", "hz", "resolution"],
    "Performance": ["performance", "speed", "fast", "slow", "lag", "lags", "lagging", "processor", "ram", "gaming", "smooth", "hang"],
    "Price": ["price", "cost", "expensive", "cheap", "value", "overpriced", "budget", "worth", "money"],
    "Design": ["design", "look", "looks", "weight", "lightweight", "heavy", "build", "body", "ergonomic", "color", "colour"],
    "Charging": ["charge", "charging", "charger", "watt", "fast charging", "usb-c", "cable"],
    "Heating": ["heat", "heating", "hot", "warm", "overheat", "overheating", "thermal"],
    "Audio & Speakers": ["speaker", "speakers", "audio", "sound", "volume", "mic", "microphone"],
    "Storage & Specs": ["storage", "ssd", "gb", "tb", "memory", "512gb", "16gb", "8gb"],
    "Software": ["software", "ui", "os", "update", "updates", "bug", "bugs", "bloatware", "android", "windows"],
}

POSITIVE_LEXICON = {
    "excellent", "amazing", "great", "good", "awesome", "fantastic", "superb", "best",
    "smooth", "fast", "love", "loved", "nice", "impressive", "reliable", "crisp",
    "bright", "lightweight", "worth", "solid", "clean", "clear", "happy",
}
NEGATIVE_LEXICON = {
    "poor", "bad", "worst", "terrible", "awful", "slow", "lag", "lags", "lagging",
    "drains", "drain", "draining", "weak", "heating", "overheating", "hot", "expensive",
    "overpriced", "issue", "issues", "problem", "problems", "disappointing", "broken",
    "blurry", "heavy", "noisy", "pathetic", "waste", "fails", "buggy",
}


class SentimentAspectAnalyzer:
    """
    3-class Sentiment & Aspect-Based Sentiment Analyzer.
    Automatically loads fine-tuned DistilBERT if available, otherwise uses pretrained
    3-class transformer with CUDA/CPU auto-detection and a safe offline fallback.
    """

    def __init__(
        self,
        pretrained_model_name: Optional[str] = None,
        finetuned_dir: Optional[str] = None,
    ):
        self.pretrained_model_name = pretrained_model_name or os.getenv(
            "SENTIMENT_MODEL_NAME", "lxyuan/distilbert-base-multilingual-cased-sentiments-student"
        )
        self.finetuned_dir = finetuned_dir or os.getenv(
            "FINETUNED_MODEL_DIR", "./ai_engine/saved_models/distilbert_sentiment"
        )
        self._pipeline = None
        self._model_version = "uninitialized"
        self._device_label = "cpu"
        self._load_failed = False

    def _ensure_loaded(self) -> None:
        if self._pipeline is not None or self._load_failed:
            return
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

            device = 0 if torch.cuda.is_available() else -1
            self._device_label = "cuda" if device == 0 else "cpu"

            ft_path = Path(self.finetuned_dir)
            if ft_path.exists() and (ft_path / "config.json").exists():
                model_source = str(ft_path)
                self._model_version = f"finetuned:{ft_path.name}"
            else:
                model_source = self.pretrained_model_name
                self._model_version = self.pretrained_model_name

            logger.info("Loading sentiment model '%s' on %s", model_source, self._device_label)
            tokenizer = AutoTokenizer.from_pretrained(model_source)
            model = AutoModelForSequenceClassification.from_pretrained(model_source)

            self._pipeline = pipeline(
                "sentiment-analysis",
                model=model,
                tokenizer=tokenizer,
                device=device,
                truncation=True,
                max_length=256,
            )
        except Exception as exc:
            logger.warning("Failed to load transformer sentiment model (%s). Using rule fallback.", exc)
            self._load_failed = True
            self._model_version = "lexicon-fallback"

    @property
    def model_version(self) -> str:
        self._ensure_loaded()
        return self._model_version

    @staticmethod
    def _normalize_label(raw_label: str) -> str:
        lbl = raw_label.strip().lower()
        if lbl in {"positive", "pos", "label_2", "2"}:
            return "positive"
        if lbl in {"negative", "neg", "label_0", "0"}:
            return "negative"
        if lbl in {"neutral", "neu", "label_1", "1"}:
            return "neutral"
        if "pos" in lbl:
            return "positive"
        if "neg" in lbl:
            return "negative"
        return "neutral"

    def _rule_predict_one(self, text: str) -> Tuple[str, float]:
        tokens = re.findall(r"[a-zA-Z']+", text.lower())
        pos_hits = 0
        neg_hits = 0
        for idx, tok in enumerate(tokens):
            negated = idx > 0 and (tokens[idx - 1] in {"not", "no", "never"} or tokens[idx - 1].endswith("n't"))
            if tok in POSITIVE_LEXICON:
                if negated:
                    neg_hits += 1
                else:
                    pos_hits += 1
            elif tok in NEGATIVE_LEXICON:
                if negated:
                    pos_hits += 1
                else:
                    neg_hits += 1

        if pos_hits > neg_hits:
            return "positive", min(0.92, 0.65 + 0.08 * (pos_hits - neg_hits))
        if neg_hits > pos_hits:
            return "negative", min(0.92, 0.65 + 0.08 * (neg_hits - pos_hits))
        return "neutral", 0.62

    def predict_batch(self, texts: List[str], batch_size: int = 32) -> List[Tuple[str, float]]:
        if not texts:
            return []
        self._ensure_loaded()
        cleaned = [clean_review_text(t) or "neutral" for t in texts]

        if self._pipeline is None:
            return [self._rule_predict_one(t) for t in cleaned]

        results: List[Tuple[str, float]] = []
        try:
            outputs = self._pipeline(cleaned, batch_size=batch_size)
            for text_item, out in zip(cleaned, outputs):
                label = self._normalize_label(str(out.get("label", "neutral")))
                score = float(out.get("score", 0.5))
                if label == "neutral" and score < 0.60:
                    rule_lbl, rule_score = self._rule_predict_one(text_item)
                    if rule_lbl in {"positive", "negative"}:
                        label, score = rule_lbl, rule_score
                results.append((label, round(score, 4)))
            return results
        except Exception as exc:
            logger.warning("Batch transformer inference failed (%s). Falling back per item.", exc)
            return [self._rule_predict_one(t) for t in cleaned]

    @staticmethod
    def detect_aspects_in_text(text: str) -> List[str]:
        lowered = text.lower()
        found: List[str] = []
        for aspect, keywords in ASPECT_KEYWORDS.items():
            for kw in keywords:
                if re.search(rf"\b{re.escape(kw)}\b", lowered):
                    found.append(aspect)
                    break
        return found

    def analyze_reviews(self, texts: List[str], batch_size: int = 32) -> List[Dict[str, Any]]:
        """
        Analyze a batch of reviews for:
        - overall 3-class sentiment + confidence
        - aspect-level sentiment per clause
        - mixed-review detection (opposite sentiments across clauses/aspects)
        """
        if not texts:
            return []

        overall_preds = self.predict_batch(texts, batch_size=batch_size)

        # Gather clauses that mention aspects for batched clause sentiment inference
        clause_texts: List[str] = []
        clause_meta: List[Tuple[int, List[str]]] = []  # (review_idx, matched_aspects)

        for idx, text in enumerate(texts):
            clauses = split_into_clauses(text)
            for clause in clauses:
                aspects = self.detect_aspects_in_text(clause)
                if aspects:
                    clause_texts.append(clause)
                    clause_meta.append((idx, aspects))

        clause_preds = self.predict_batch(clause_texts, batch_size=batch_size) if clause_texts else []

        # Aggregate aspect sentiments per review
        review_aspects: Dict[int, Dict[str, Dict[str, Any]]] = {i: {} for i in range(len(texts))}
        for (rev_idx, aspects), (c_sent, c_conf) in zip(clause_meta, clause_preds):
            for asp in aspects:
                existing = review_aspects[rev_idx].get(asp)
                if not existing or c_conf > existing["confidence"]:
                    review_aspects[rev_idx][asp] = {
                        "aspect": asp,
                        "sentiment": c_sent,
                        "confidence": round(c_conf, 4),
                    }

        final_results: List[Dict[str, Any]] = []
        for idx, (ov_sent, ov_conf) in enumerate(overall_preds):
            aspect_list = list(review_aspects[idx].values())
            aspect_polarities = {a["sentiment"] for a in aspect_list if a["sentiment"] in {"positive", "negative"}}
            is_mixed = len(aspect_polarities) > 1 or (
                len(split_into_clauses(texts[idx])) > 1
                and has_negation(texts[idx])
                and "positive" in aspect_polarities
                and "negative" in aspect_polarities
            )

            final_sentiment = "neutral" if is_mixed else ov_sent
            final_results.append(
                {
                    "sentiment": final_sentiment,
                    "confidence": round(ov_conf, 4),
                    "is_mixed": is_mixed,
                    "aspects": aspect_list,
                    "model_version": self.model_version,
                }
            )

        return final_results
