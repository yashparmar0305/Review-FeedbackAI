"""
Generate realistic product review datasets (100, 1,000, and 6,000 rows)
for testing validation, exact duplicates, semantic duplicates, negations,
mixed reviews, and dashboard performance.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent

POSITIVE_TEMPLATES = [
    "Battery backup is amazing and easily lasts a full day",
    "Battery life is excellent even with heavy usage",
    "Camera quality is outstanding in daylight and low light",
    "Display is bright, crisp, and super smooth at 120Hz",
    "Performance is blazing fast with zero lag during multitasking",
    "Charging speed is super fast and convenient",
    "Design feels lightweight, premium, and comfortable to hold",
    "Speakers deliver clear and loud stereo sound",
    "Great value for money at this price point",
    "Software experience is clean and responsive",
]

NEGATIVE_TEMPLATES = [
    "Battery drains very quickly after a couple of hours",
    "Battery backup is poor and needs frequent charging",
    "Battery life needs improvement under normal use",
    "Camera quality is very poor in indoor lighting",
    "Photos look blurry and camera shutter is slow",
    "Phone heats up noticeably while gaming or charging",
    "Heating issues happen even during short video calls",
    "Charging is slow and charger gets warm",
    "Display brightness is weak outdoors in sunlight",
    "Performance lags when switching between heavy apps",
    "Phone is expensive compared to similar models",
    "Battery is not excellent as advertised",
]

NEUTRAL_AND_MIXED_TEMPLATES = [
    "Phone comes with 8GB RAM and 256GB storage",
    "Camera is excellent, but battery is poor",
    "Display quality is great, however heating issues occur while gaming",
    "Performance is smooth, although charging speed is average",
    "Design is sleek, but speakers could be louder",
    "Standard smartphone packaging with USB-C cable included",
    "Build quality is decent for daily office tasks",
]

INVALID_SAMPLES = ["", "   ", "N/A", "--", "ok"]


def generate_csv(target_rows: int, filename: str, seed: int = 42) -> Path:
    rng = random.Random(seed)
    start_dt = date(2026, 8, 1)
    out_path = OUT_DIR / filename

    # Approx 50% positive, 33.3% negative, 16.7% neutral/mixed (matches guide example)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Customer ID", "Product", "Feedback", "Date", "Source"])

        for i in range(1, target_rows + 1):
            cust_id = f"CUST-{rng.randint(1000, 1000 + max(50, int(target_rows * 0.75)))}"
            rev_date = (start_dt + timedelta(days=rng.randint(0, 120))).isoformat()
            source = rng.choice(["Verified Buyer", "App Survey", "Support Portal", "Retail Partner"])

            # Inject ~2% invalid records for validation testing
            if i % 50 == 0:
                text = rng.choice(INVALID_SAMPLES)
            else:
                roll = rng.random()
                if roll < 0.50:
                    text = rng.choice(POSITIVE_TEMPLATES)
                elif roll < 0.833:
                    text = rng.choice(NEGATIVE_TEMPLATES)
                else:
                    text = rng.choice(NEUTRAL_AND_MIXED_TEMPLATES)

            writer.writerow([cust_id, "Samsung Galaxy S25", text, rev_date, source])

    return out_path


def main() -> None:
    for count, fname in [
        (100, "sample_reviews_100.csv"),
        (1000, "sample_reviews_1000.csv"),
        (6000, "sample_reviews_6000.csv"),
    ]:
        path = generate_csv(count, fname)
        print(f"Generated {path} ({count} rows)")


if __name__ == "__main__":
    main()
