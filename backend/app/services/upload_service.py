import hashlib
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models.models import Product, Review, UploadedFile

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

FEEDBACK_COLUMN_ALIASES = ["feedback", "feedback_text", "review", "review_text", "comment", "comments", "text"]
CUSTOMER_COLUMN_ALIASES = ["customer id", "customer_id", "cust_id", "user_id", "reviewer_id"]
DATE_COLUMN_ALIASES = ["date", "review_date", "created_at", "timestamp"]
SOURCE_COLUMN_ALIASES = ["source", "platform", "channel"]


def normalize_for_hash(text: str) -> str:
    """Normalize whitespace and casing for exact-duplicate detection while preserving negations."""
    cleaned = re.sub(r"\s+", " ", text.strip()).lower()
    return cleaned


def compute_text_hash(cleaned_text: str) -> str:
    return hashlib.sha256(cleaned_text.encode("utf-8")).hexdigest()


def _find_column(columns: List[str], aliases: List[str]) -> Optional[str]:
    lowered_map = {col.strip().lower(): col for col in columns}
    for alias in aliases:
        if alias in lowered_map:
            return lowered_map[alias]
    return None


def _read_dataframe(file_path: Path, ext: str) -> pd.DataFrame:
    try:
        if ext == ".csv":
            try:
                return pd.read_csv(file_path, dtype=str, keep_default_na=False)
            except UnicodeDecodeError:
                return pd.read_csv(file_path, dtype=str, keep_default_na=False, encoding="latin-1")
        if ext == ".xlsx":
            return pd.read_excel(file_path, dtype=str, keep_default_na=False, engine="openpyxl")
        if ext == ".xls":
            return pd.read_excel(file_path, dtype=str, keep_default_na=False, engine="xlrd")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse uploaded file: {exc}",
        ) from exc
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file format.")


def process_review_upload(
    db: Session,
    product: Product,
    company_id: int,
    upload_dir: Path,
    file: UploadFile,
) -> UploadedFile:
    """Save CSV/XLSX/XLS file, validate rows, detect exact duplicates, and persist reviews."""
    filename = Path(file.filename or "reviews.csv").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed formats: CSV, XLSX, XLS.",
        )

    product_upload_dir = upload_dir / f"product_{product.id}"
    product_upload_dir.mkdir(parents=True, exist_ok=True)
    # Prevent two simultaneous uploads of the same product file from passing
    # the duplicate check before either upload is committed.
    db.query(Product).filter(Product.id == product.id).with_for_update().first()
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    content_hash = hashlib.sha256(content).digest()
    previous_uploads = (
        db.query(UploadedFile)
        .filter(UploadedFile.product_id == product.id)
        .all()
    )
    for previous_upload in previous_uploads:
        previous_path = Path(previous_upload.file_path)
        try:
            if previous_path.is_file() and hashlib.sha256(previous_path.read_bytes()).digest() == content_hash:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"This exact file was already uploaded as '{previous_upload.filename}'. Choose a different file to avoid importing it twice.",
                )
        except OSError:
            # A missing old upload file should not prevent a new valid upload.
            continue

    saved_path = product_upload_dir / filename
    if saved_path.exists():
        stem = saved_path.stem
        counter = 1
        while saved_path.exists():
            saved_path = product_upload_dir / f"{stem}_{counter}{ext}"
            counter += 1

    saved_path.write_bytes(content)

    df = _read_dataframe(saved_path, ext)
    if df.empty:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file has no data rows.")

    columns = list(df.columns)
    feedback_col = _find_column(columns, FEEDBACK_COLUMN_ALIASES)
    if not feedback_col:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Missing required feedback column. Expected one of: "
                + ", ".join(FEEDBACK_COLUMN_ALIASES)
            ),
        )

    customer_col = _find_column(columns, CUSTOMER_COLUMN_ALIASES)
    date_col = _find_column(columns, DATE_COLUMN_ALIASES)
    source_col = _find_column(columns, SOURCE_COLUMN_ALIASES)

    upload_record = UploadedFile(
        product_id=product.id,
        company_id=company_id,
        filename=filename,
        file_path=str(saved_path),
        total_rows=len(df),
        status="uploaded",
    )
    db.add(upload_record)
    db.flush()

    # Load existing representative reviews for this product so duplicates across uploads are also detected
    existing_reps: Dict[str, Review] = {}
    existing_rows = (
        db.query(Review)
        .filter(
            Review.product_id == product.id,
            Review.is_valid.is_(True),
            Review.is_exact_duplicate.is_(False),
        )
        .all()
    )
    for row in existing_rows:
        if row.text_hash:
            existing_reps[row.text_hash] = row

    valid_count = 0
    duplicate_count = 0
    invalid_count = 0

    for idx, row in df.iterrows():
        raw_text = str(row.get(feedback_col, "")).strip()
        customer_id = str(row.get(customer_col, "")).strip() if customer_col else f"ROW-{idx + 1}"
        if not customer_id:
            customer_id = f"ROW-{idx + 1}"
        review_date = str(row.get(date_col, "")).strip() if date_col else None
        source = str(row.get(source_col, "")).strip() if source_col else "Company CSV Upload"
        if not source:
            source = "Company CSV Upload"

        # Validate review text
        is_valid = True
        invalid_reason = None
        if not raw_text or raw_text.lower() in {"nan", "none", "null", "n/a", "-"}:
            is_valid = False
            invalid_reason = "Empty feedback text"
        elif len(raw_text) < 3 or not re.search(r"[a-zA-Z0-9]", raw_text):
            is_valid = False
            invalid_reason = "Invalid or non-informative text"

        if not is_valid:
            invalid_count += 1
            db.add(
                Review(
                    product_id=product.id,
                    upload_id=upload_record.id,
                    external_customer_id=customer_id,
                    original_text=raw_text or "[EMPTY]",
                    cleaned_text="",
                    text_hash=None,
                    source=source,
                    review_date=review_date,
                    is_valid=False,
                    invalid_reason=invalid_reason,
                    is_exact_duplicate=False,
                    occurrence_count=1,
                )
            )
            continue

        valid_count += 1
        norm_text = normalize_for_hash(raw_text)
        text_hash = compute_text_hash(norm_text)

        if text_hash in existing_reps:
            duplicate_count += 1
            rep = existing_reps[text_hash]
            rep.occurrence_count += 1
            db.add(
                Review(
                    product_id=product.id,
                    upload_id=upload_record.id,
                    external_customer_id=customer_id,
                    original_text=raw_text,
                    cleaned_text=re.sub(r"\s+", " ", raw_text).strip(),
                    text_hash=text_hash,
                    source=source,
                    review_date=review_date,
                    is_valid=True,
                    is_exact_duplicate=True,
                    duplicate_of_review_id=rep.id,
                    occurrence_count=1,
                )
            )
        else:
            new_rep = Review(
                product_id=product.id,
                upload_id=upload_record.id,
                external_customer_id=customer_id,
                original_text=raw_text,
                cleaned_text=re.sub(r"\s+", " ", raw_text).strip(),
                text_hash=text_hash,
                source=source,
                review_date=review_date,
                is_valid=True,
                is_exact_duplicate=False,
                occurrence_count=1,
            )
            db.add(new_rep)
            db.flush()
            existing_reps[text_hash] = new_rep

    upload_record.valid_rows = valid_count
    upload_record.exact_duplicates_count = duplicate_count
    upload_record.invalid_rows_count = invalid_count
    db.commit()
    db.refresh(upload_record)
    return upload_record
