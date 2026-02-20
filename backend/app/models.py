import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel
from sqlalchemy import String, Text, DateTime, Integer, Uuid, Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class DocumentStatus(str, Enum):
    processing = "processing"
    completed = "completed"
    failed = "failed"


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "document"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    upload_date: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    markdown_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        SAEnum(DocumentStatus), default=DocumentStatus.processing
    )


# --- Pydantic response models ---


class DocumentListItem(BaseModel):
    id: str
    filename: str
    upload_date: str
    status: DocumentStatus
    page_count: int | None


class DocumentDetail(DocumentListItem):
    summary: str | None


class UploadResponse(BaseModel):
    id: str
    status: DocumentStatus
