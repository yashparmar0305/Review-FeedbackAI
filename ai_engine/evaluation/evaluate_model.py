"""
Evaluate any saved DistilBERT / Transformer 3-class sentiment model on an unseen test CSV
and output Accuracy, Precision, Recall, F1 Score (overall & per-class) + Markdown report.
"""

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.preprocessing.cleaner import clean_review_text  # noqa: E402

LABEL_MAP = {"negative": 0, "neutral": 1, "positive": 2, "label_0": 0, "label_1": 1, "label_2": 2}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate saved sentiment model on unseen test CSV.")
    parser.add_argument(
        "--model_dir",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "saved_models" / "distilbert_sentiment"),
    )
    parser.add_argument(
        "--test_csv",
        type=str,
        default=str(PROJECT_ROOT / "ai_engine" / "saved_models" / "distilbert_sentiment" / "test_split.csv"),
    )
    args = parser.parse_args()

    model_dir = Path(args.model_dir)
    test_csv = Path(args.test_csv)
    if not model_dir.exists() or not (model_dir / "config.json").exists():
        raise FileNotFoundError(f"Saved model not found at {model_dir}. Run train_distilbert.py first.")
    if not test_csv.exists():
        raise FileNotFoundError(f"Test CSV not found at {test_csv}.")

    df = pd.read_csv(test_csv, dtype=str).dropna()
    text_col = "cleaned_text" if "cleaned_text" in df.columns else ("text" if "text" in df.columns else df.columns[0])
    label_col = "label_str" if "label_str" in df.columns else ("sentiment" if "sentiment" in df.columns else df.columns[1])

    texts = [clean_review_text(t) for t in df[text_col].tolist()]
    y_true = [LABEL_MAP[s.strip().lower()] for s in df[label_col].tolist()]

    device = 0 if torch.cuda.is_available() else -1
    tok = AutoTokenizer.from_pretrained(str(model_dir))
    mdl = AutoModelForSequenceClassification.from_pretrained(str(model_dir))
    clf = pipeline("sentiment-analysis", model=mdl, tokenizer=tok, device=device, truncation=True, max_length=128)

    preds_raw = clf(texts, batch_size=32)
    y_pred = [LABEL_MAP[str(p["label"]).strip().lower()] for p in preds_raw]

    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(y_true, y_pred, average="weighted", zero_division=0)
    report_dict = classification_report(
        y_true,
        y_pred,
        target_names=["negative", "neutral", "positive"],
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true, y_pred).tolist()

    out_dir = Path(__file__).resolve().parent
    summary = {
        "model_dir": str(model_dir),
        "test_samples": len(y_true),
        "accuracy": round(float(acc), 4),
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1_score": round(float(f1), 4),
        "per_class": report_dict,
        "confusion_matrix": cm,
    }
    (out_dir / "evaluation_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# DistilBERT Sentiment Model Evaluation Report",
        "",
        f"- **Model:** `{model_dir}`",
        f"- **Unseen Test Samples:** `{len(y_true)}`",
        f"- **Accuracy:** `{acc:.4f}`",
        f"- **Precision (Weighted):** `{prec:.4f}`",
        f"- **Recall (Weighted):** `{rec:.4f}`",
        f"- **F1 Score (Weighted):** `{f1:.4f}`",
        "",
        "## Per-Class Performance",
        "",
        "| Class | Precision | Recall | F1 Score | Support |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for cls in ["negative", "neutral", "positive"]:
        c = report_dict.get(cls, {})
        md_lines.append(
            f"| {cls.title()} | {c.get('precision', 0):.4f} | {c.get('recall', 0):.4f} | {c.get('f1-score', 0):.4f} | {int(c.get('support', 0))} |"
        )
    (out_dir / "evaluation_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print("\n".join(md_lines))


if __name__ == "__main__":
    main()
