import logging
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.auth.security import get_current_company, get_current_user, get_optional_user, require_role
from app.config import get_settings
from app.database import get_db
from app.models.models import AnalysisJob, Company, Product, User
from app.schemas.schemas import (
    AnalyzeResponse,
    JobStatusOut,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    UploadResponse,
)
from app.services.analytics_service import (
    build_product_analytics_payload,
    fetch_groups_with_samples,
    fetch_recommendations,
    fetch_reviews_serialized,
)
from app.services.export_service import generate_analytics_pdf, generate_reviews_csv
from app.services.upload_service import process_review_upload

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(tags=["Company & Products"])


def _serialize_product(product: Product, preview: bool = False) -> ProductOut:
    description = product.description
    if preview and description:
        preview_length = max(1, min(160, (len(description) + 9) // 10))
        description = description[:preview_length].rstrip() + ("…" if len(description) > preview_length else "")
    return ProductOut(
        id=product.id,
        company_id=product.company_id,
        company_name=product.company.company_name if product.company else None,
        name=product.name,
        brand=product.brand,
        category=product.category,
        description=description,
        product_link=None if preview else product.product_link,
        image_url=product.image_url,
        status=product.status,
        created_at=product.created_at,
    )


def _get_company_product_or_404(db: Session, product_id: int, user: User) -> Product:
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    if user.role != "admin":
        if not user.company or product.company_id != user.company.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this company's product.",
            )
    return product


@router.post("/companies/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    company: Company = Depends(get_current_company),
    db: Session = Depends(get_db),
):
    product = Product(
        company_id=company.id,
        name=payload.name.strip(),
        brand=payload.brand.strip(),
        category=payload.category.strip(),
        description=payload.description.strip() if payload.description else None,
        product_link=payload.product_link.strip() if payload.product_link else None,
        image_url=payload.image_url.strip() if payload.image_url else None,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.get("/companies/products", response_model=List[ProductOut])
def list_company_products(
    company: Company = Depends(get_current_company),
    db: Session = Depends(get_db),
):
    products = (
        db.query(Product)
        .filter(Product.company_id == company.id)
        .order_by(Product.created_at.desc())
        .all()
    )
    return [_serialize_product(p) for p in products]


@router.post("/products/{product_id}/image", response_model=ProductOut)
def upload_product_image(
    product_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    ext = Path(file.filename or "image.png").suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid image format.")

    img_dir = settings.upload_path / "product_images"
    img_dir.mkdir(parents=True, exist_ok=True)
    target_name = f"product_{product.id}_{uuid.uuid4().hex[:8]}{ext}"
    target_path = img_dir / target_name
    target_path.write_bytes(file.file.read())

    product.image_url = f"/uploads/product_images/{target_name}"
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.get("/products", response_model=List[ProductOut])
def list_products(
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    products = (
        db.query(Product)
        .filter(Product.status == "active")
        .order_by(Product.created_at.desc())
        .all()
    )
    return [_serialize_product(p, preview=current_user is None) for p in products]


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.id == product_id)
    if current_user is None:
        query = query.filter(Product.status == "active")
    product = query.first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    return _serialize_product(product, preview=current_user is None)


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    db.delete(product)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/products/{product_id}/upload", response_model=UploadResponse)
def upload_feedback_file(
    product_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    upload_record = process_review_upload(
        db=db,
        product=product,
        company_id=product.company_id,
        upload_dir=settings.upload_path,
        file=file,
    )
    return UploadResponse(
        upload_id=upload_record.id,
        product_id=product.id,
        filename=upload_record.filename,
        total_rows=upload_record.total_rows,
        valid_rows=upload_record.valid_rows,
        exact_duplicates_count=upload_record.exact_duplicates_count,
        invalid_rows_count=upload_record.invalid_rows_count,
        status=upload_record.status,
    )


def _run_inline_fallback(product_id: int, job_id: str) -> None:
    from workers.tasks import run_analysis_pipeline

    run_analysis_pipeline(product_id=product_id, job_id=job_id)


@router.post("/products/{product_id}/analyze", response_model=AnalyzeResponse)
def start_ai_analysis(
    product_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    # Serialize analysis starts for this product so near-simultaneous requests
    # cannot both create and dispatch separate jobs.
    db.query(Product).filter(Product.id == product.id).with_for_update().first()
    active_job = (
        db.query(AnalysisJob)
        .filter(
            AnalysisJob.product_id == product.id,
            AnalysisJob.status.in_(["pending", "running"]),
        )
        .order_by(AnalysisJob.created_at.desc())
        .first()
    )
    if active_job:
        return AnalyzeResponse(
            job_id=active_job.job_id,
            product_id=product.id,
            status=active_job.status,
            stage=active_job.stage,
            progress=active_job.progress,
        )

    job_id = str(uuid.uuid4())
    job = AnalysisJob(
        job_id=job_id,
        product_id=product.id,
        status="pending",
        stage="Queued for AI processing",
        progress=5,
    )
    db.add(job)
    db.commit()

    # Dispatch via Celery + Redis; if Redis broker is unavailable in local dev, fallback to BackgroundTasks
    try:
        from workers.tasks import analyze_product_reviews_task

        analyze_product_reviews_task.apply_async(args=[product.id, job_id], task_id=job_id)
    except Exception as exc:
        logger.warning("Celery dispatch failed (%s); falling back to FastAPI background task.", exc)
        background_tasks.add_task(_run_inline_fallback, product.id, job_id)

    return AnalyzeResponse(
        job_id=job_id,
        product_id=product.id,
        status="pending",
        stage="Queued for AI processing",
        progress=5,
    )


@router.get("/jobs/{job_id}", response_model=JobStatusOut)
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(AnalysisJob).filter(AnalysisJob.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")
    return JobStatusOut(
        job_id=job.job_id,
        product_id=job.product_id,
        status=job.status,
        stage=job.stage,
        progress=job.progress,
        error_message=job.error_message,
        updated_at=job.updated_at,
    )


@router.get("/products/{product_id}/analytics")
def get_product_analytics(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    _get_company_product_or_404(db, product_id, current_user)
    return build_product_analytics_payload(db, product_id)


@router.get("/products/{product_id}/reviews")
def get_product_reviews(
    product_id: int,
    sentiment: Optional[str] = Query(default=""),
    topic: Optional[str] = Query(default=""),
    keyword: Optional[str] = Query(default=""),
    duplicate_only: bool = Query(default=False),
    include_invalid: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    _get_company_product_or_404(db, product_id, current_user)
    return fetch_reviews_serialized(
        db=db,
        product_id=product_id,
        sentiment=sentiment or "",
        topic=topic or "",
        keyword=keyword or "",
        duplicate_only=duplicate_only,
        include_invalid=include_invalid,
        limit=limit,
        offset=offset,
    )


@router.get("/products/{product_id}/groups")
def get_product_groups(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    _get_company_product_or_404(db, product_id, current_user)
    return fetch_groups_with_samples(db, product_id)


@router.get("/products/{product_id}/recommendations")
def get_product_recommendations(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    _get_company_product_or_404(db, product_id, current_user)
    return fetch_recommendations(db, product_id)


@router.get("/products/{product_id}/export/csv")
def export_product_csv(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    csv_data = generate_reviews_csv(db, product)
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="product_{product.id}_feedback_report.csv"'},
    )


@router.get("/products/{product_id}/export/pdf")
def export_product_pdf(
    product_id: int,
    current_user: User = Depends(require_role("company", "admin")),
    db: Session = Depends(get_db),
):
    product = _get_company_product_or_404(db, product_id, current_user)
    pdf_bytes = generate_analytics_pdf(db, product)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="product_{product.id}_intelligence_report.pdf"'},
    )
