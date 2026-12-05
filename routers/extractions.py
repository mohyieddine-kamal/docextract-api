import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from auth import require_api_key
from database import get_db
from models import Extraction, ExtractionStatus
from schemas import ExtractionListOut, ExtractionOut
from services.extraction import ExtractionError, extract

router = APIRouter(
    prefix="/extractions",
    tags=["extractions"],
    dependencies=[Depends(require_api_key)],
)

ALLOWED_TYPES = {"application/pdf", "image/png", "image/jpeg", "image/webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("", response_model=ExtractionOut, status_code=status.HTTP_201_CREATED)
async def create_extraction(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_TYPES))}",
        )

    file_bytes = await file.read(MAX_FILE_SIZE + 1)
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File larger than 10 MB")
    if not file_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")

    extraction = Extraction(filename=file.filename or "document", content_type=file.content_type)
    db.add(extraction)
    db.commit()

    try:
        # The Gemini SDK call is blocking: run it in a thread so the
        # server keeps answering other requests in the meantime
        extraction.extracted_data = await run_in_threadpool(extract, file_bytes, file.content_type)
        extraction.status = ExtractionStatus.completed
    except ExtractionError as error:
        extraction.status = ExtractionStatus.failed
        extraction.error_message = str(error)

    db.commit()
    db.refresh(extraction)
    return extraction


@router.get("", response_model=ExtractionListOut)
def list_extractions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Extraction).count()
    items = (
        db.query(Extraction)
        .order_by(Extraction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ExtractionListOut(total=total, page=page, page_size=page_size, items=items)


@router.get("/{extraction_id}", response_model=ExtractionOut)
def get_extraction(extraction_id: uuid.UUID, db: Session = Depends(get_db)):
    extraction = db.get(Extraction, extraction_id)
    if extraction is None:
        raise HTTPException(status_code=404, detail="Extraction not found")
    return extraction


@router.delete("/{extraction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_extraction(extraction_id: uuid.UUID, db: Session = Depends(get_db)):
    extraction = db.get(Extraction, extraction_id)
    if extraction is None:
        raise HTTPException(status_code=404, detail="Extraction not found")
    db.delete(extraction)
    db.commit()
