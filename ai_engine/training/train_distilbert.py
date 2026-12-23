"""
DistilBERT 3-Class Sentiment Fine-Tuning Pipeline (Section 8 of Project Guide).
Supports:
- Labeled CSV input (columns: text/Feedback, label/sentiment in {negative, neutral, positive})
- Automatic benchmark dataset creation if no external CSV is provided
- Negation-preserving preprocessing ('not', 'never', 'no' kept intact)
- Train / Validation / Test stratified split
- Saves fine-tuned weights, tokenizer, and test split evaluation report.
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Tuple

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.preprocessing.cleaner import clean_review_text  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

LABEL2ID: Dict[str, int] = {"negative": 0, "neutral": 1, "positive": 2}
ID2LABEL: Dict[int, str] = {v: k for k, v in LABEL2ID.items()}


class ReviewTorchDataset(Dataset):
    def __init__(self, encodings: Dict[str, list], labels: list):
        self.encodings = encodings
        self.labels = labels

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item


def build_training_csv(target_path: Path) -> Path:
    """Create a diverse labeled training dataset (Positive/Negative/Neutral) if not supplied."""
    pos = [
        "Battery backup is amazing and lasts all day",
        "Camera quality is crystal clear even at night",
        "Display brightness and 120Hz smoothness are awesome",
        "Performance is super fast with zero lag",
        "Fast charging fills the battery in under an hour",
        "Lightweight design and premium build quality",
        "Great value for the price and reliable software",
        "Speakers sound loud, rich, and balanced",
        "Best smartphone purchase I made this year",
        "Screen resolution is sharp and colors look vibrant",
        "Battery life is not bad at all, actually impressive",
        "Gaming performance stays smooth without any frame drops",
        "Camera is excellent",
        "Battery is excellent",
        "Display is bright and crisp",
        "Performance is great",
        "Build quality is solid and premium",
        "Charging speed is super fast",
    ]
    neg = [
        "Battery drains very quickly within a few hours",
        "Battery backup is poor and unreliable",
        "Camera quality is blurry and terrible indoors",
        "Phone heats up badly while charging or gaming",
        "Heating issue makes the device uncomfortable to hold",
        "Performance lags constantly when opening apps",
        "Phone is overpriced and not worth the money",
        "Charging speed is very slow and takes forever",
        "Display is dim outdoors and hard to read",
        "Speakers sound muffled and weak at full volume",
        "Battery is not excellent as claimed by the brand",
        "Software has too many bugs and freezes often",
        "Battery is poor",
        "Camera is poor",
        "Heating issues are terrible",
        "Display brightness is weak",
        "Performance is very slow",
        "Phone is expensive and disappointing",
    ]
    neu = [
        "Phone comes with 8GB RAM and 256GB storage",
        "Standard box contents include USB-C cable and manual",
        "Device arrived on time in standard packaging",
        "Weight is around 190 grams with matte plastic frame",
        "Available in black, silver, and blue color variants",
        "Build quality is okay for everyday office use",
        "Battery life is average and meets basic needs",
        "Price is similar to other mid-range models",
        "Screen size is 6.5 inches with standard OLED panel",
        "It supports dual SIM and 5G bands",
        "Phone includes 8GB RAM and 256GB storage",
        "Dimensions and port layout match the specification sheet",
        "Comes with standard 1 year manufacturer warranty",
        "Software ships with default system apps",
        "Color finish is matte grey",
        "Package contains charger and quick start guide",
        "Storage capacity is 128GB",
        "Processor model is listed on the box",
    ]

    rows = []
    # Expand with mild phrasing variations so split has clean coverage
    prefixes = ["", "Overall ", "Honestly, ", "In daily use, ", "After one month: ", "Review: "]
    for p in prefixes:
        for t in pos:
            rows.append({"text": f"{p}{t}".strip(), "sentiment": "positive"})
        for t in neg:
            rows.append({"text": f"{p}{t}".strip(), "sentiment": "negative"})
        for t in neu:
            rows.append({"text": f"{p}{t}".strip(), "sentiment": "neutral"})

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=42).reset_index(drop=True)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target_path, index=False)
    logger.info("Created labeled training dataset at %s (%d rows)", target_path, len(df))
    return target_path


def load_and_preprocess(csv_path: Path) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(csv_path, dtype=str).dropna()
    text_col = "text" if "text" in df.columns else ("Feedback" if "Feedback" in df.columns else df.columns[0])
    label_col = "sentiment" if "sentiment" in df.columns else ("label" if "label" in df.columns else df.columns[1])

    df["cleaned_text"] = df[text_col].astype(str).apply(clean_review_text)
    df["label_str"] = df[label_col].astype(str).str.strip().str.lower()
    df = df[df["cleaned_text"].str.len() >= 3]
    df = df[df["label_str"].isin(LABEL2ID.keys())].copy()
    df["label_id"] = df["label_str"].map(LABEL2ID)

    # Deduplicate before splitting to avoid train/test leakage
    df = df.drop_duplicates(subset=["cleaned_text"]).reset_index(drop=True)

    train_df, temp_df = train_test_split(
        df, test_size=0.30, random_state=42, stratify=df["label_id"]
    )
    val_df, test_df = train_test_split(
        temp_df, test_size=0.50, random_state=42, stratify=temp_df["label_id"]
    )
    return train_df, val_df, test_df


def compute_metrics(eval_pred) -> Dict[str, float]:
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    acc = accuracy_score(labels, preds)
    prec, rec, f1, _ = precision_recall_fscore_support(labels, preds, average="weighted", zero_division=0)
    return {
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1": round(float(f1), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT for 3-class sentiment analysis.")
    parser.add_argument(
        "--dataset",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "datasets" / "labeled_sentiment_train.csv"),
    )
    parser.add_argument("--base_model", type=str, default="distilbert-base-uncased")
    parser.add_argument(
        "--output_dir",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "saved_models" / "distilbert_sentiment"),
    )
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=5e-5)
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        build_training_csv(dataset_path)

    train_df, val_df, test_df = load_and_preprocess(dataset_path)
    logger.info("Split sizes -> Train: %d, Val: %d, Test: %d", len(train_df), len(val_df), len(test_df))

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    train_enc = tokenizer(train_df["cleaned_text"].tolist(), truncation=True, padding=True, max_length=128)
    val_enc = tokenizer(val_df["cleaned_text"].tolist(), truncation=True, padding=True, max_length=128)
    test_enc = tokenizer(test_df["cleaned_text"].tolist(), truncation=True, padding=True, max_length=128)

    train_ds = ReviewTorchDataset(train_enc, train_df["label_id"].tolist())
    val_ds = ReviewTorchDataset(val_enc, val_df["label_id"].tolist())
    test_ds = ReviewTorchDataset(test_enc, test_df["label_id"].tolist())

    model = AutoModelForSequenceClassification.from_pretrained(
        args.base_model,
        num_labels=len(LABEL2ID),
        id2label=ID2LABEL,
        label2id=LABEL2ID,
    )

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    checkpoints_dir = out_dir / "_checkpoints"

    training_args = TrainingArguments(
        output_dir=str(checkpoints_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        eval_strategy="epoch",
        save_strategy="no",
        fp16=torch.cuda.is_available(),
        logging_steps=10,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        compute_metrics=compute_metrics,
    )

    logger.info("Starting DistilBERT fine-tuning on device=%s", "cuda" if torch.cuda.is_available() else "cpu")
    trainer.train()

    # Evaluate on unseen test split
    test_preds_out = trainer.predict(test_ds)
    y_true = test_df["label_id"].tolist()
    y_pred = np.argmax(test_preds_out.predictions, axis=-1).tolist()

    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, average="weighted", zero_division=0)
    per_class = classification_report(
        y_true,
        y_pred,
        target_names=["negative", "neutral", "positive"],
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred).tolist()

    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    test_df.to_csv(out_dir / "test_split.csv", index=False)

    eval_dir = PROJECT_ROOT / "ai_engine" / "evaluation"
    eval_dir.mkdir(parents=True, exist_ok=True)
    report_payload = {
        "base_model": args.base_model,
        "saved_model_dir": str(out_dir),
        "dataset_path": str(dataset_path),
        "split_counts": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
        "test_metrics": {
            "accuracy": round(float(acc), 4),
            "precision_weighted": round(float(prec), 4),
            "recall_weighted": round(float(rec), 4),
            "f1_weighted": round(float(f1), 4),
        },
        "per_class_report": per_class,
        "confusion_matrix_labels": ["negative", "neutral", "positive"],
        "confusion_matrix": cm,
    }
    (eval_dir / "evaluation_report.json").write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    logger.info("Saved fine-tuned model to %s and metrics to %s", out_dir, eval_dir / "evaluation_report.json")


if __name__ == "__main__":
    main()
