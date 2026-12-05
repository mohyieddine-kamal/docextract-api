import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from models import ExtractionStatus


class ExtractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    status: ExtractionStatus
    extracted_data: Optional[dict] = None
    error_message: Optional[str] = None
    created_at: datetime


class ExtractionListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[ExtractionOut]
