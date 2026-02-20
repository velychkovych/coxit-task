import asyncio
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Document, DocumentDetail, DocumentListItem, DocumentStatus, UploadResponse
from app.services.parser import parse_pdf
from app.services.summarizer import summarize_markdown

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


async def process_document(document_id: str, file_path: str) -> None:
    """Background task: parse PDF and generate summary."""
    from app.database import engine

    with Session(engine) as session:
        doc = session.get(Document, uuid.UUID(document_id))
        if not doc:
            return
        try:
            markdown, page_count, images_b64 = await asyncio.to_thread(parse_pdf, file_path)
            doc.markdown_content = markdown
            doc.page_count = page_count

            summary_json = await summarize_markdown(markdown, images_b64)
            doc.summary = summary_json
            doc.status = DocumentStatus.completed
        except Exception:
            logger.exception("Failed to process document %s", document_id)
            doc.status = DocumentStatus.failed
        finally:
            session.add(doc)
            session.commit()


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    # Save with unique prefix to avoid collisions; strip directory traversal
    safe_name = f"{uuid.uuid4().hex[:8]}_{Path(file.filename).name}"
    save_path = UPLOAD_DIR / safe_name
    size = 0
    try:
        with save_path.open("wb") as f:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)} MB",
                    )
                f.write(chunk)
    except HTTPException:
        save_path.unlink(missing_ok=True)
        raise

    # Create DB record
    doc = Document(filename=file.filename)
    session.add(doc)
    session.commit()
    session.refresh(doc)

    # Kick off background processing
    background_tasks.add_task(process_document, str(doc.id), str(save_path))

    return {"id": str(doc.id), "status": doc.status}


@router.get("/documents", response_model=list[DocumentListItem])
def list_documents(session: Session = Depends(get_session)):
    docs = (
        session.execute(
            select(Document).order_by(Document.upload_date.desc()).limit(5)
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(d.id),
            "filename": d.filename,
            "upload_date": d.upload_date.isoformat(),
            "status": d.status,
            "page_count": d.page_count,
        }
        for d in docs
    ]


@router.get("/documents/{document_id}", response_model=DocumentDetail)
def get_document(document_id: uuid.UUID, session: Session = Depends(get_session)):
    doc = session.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": str(doc.id),
        "filename": doc.filename,
        "upload_date": doc.upload_date.isoformat(),
        "status": doc.status,
        "page_count": doc.page_count,
        "summary": doc.summary,
    }
