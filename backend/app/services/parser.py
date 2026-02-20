import base64
import io
import logging

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import PictureItem

logger = logging.getLogger(__name__)

# Singleton converter — models are loaded once and reused across requests
_converter: DocumentConverter | None = None


def _get_converter() -> DocumentConverter:
    global _converter
    if _converter is None:
        pipeline_options = PdfPipelineOptions()
        pipeline_options.generate_picture_images = True
        pipeline_options.images_scale = 1.0

        _converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )
        logger.info("DocumentConverter initialized")
    return _converter


def parse_pdf(file_path: str) -> tuple[str, int, list[str]]:
    """Parse a PDF file and return (markdown_content, page_count, image_b64_list).

    Images are returned as base64-encoded PNG strings for downstream
    processing by a vision model.
    """
    converter = _get_converter()
    result = converter.convert(file_path)
    doc = result.document

    markdown = doc.export_to_markdown()
    page_count = len(doc.pages)

    # Extract images as base64
    images_b64: list[str] = []
    for element, _level in doc.iterate_items():
        if isinstance(element, PictureItem):
            pil_img = element.get_image(doc)
            if pil_img is None:
                continue
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            images_b64.append(base64.b64encode(buf.getvalue()).decode("utf-8"))
            buf.close()

    logger.info("Extracted %d images from %s", len(images_b64), file_path)
    return markdown, page_count, images_b64
