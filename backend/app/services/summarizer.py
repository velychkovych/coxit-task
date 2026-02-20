import asyncio
import os
import re
import logging

from openai import AsyncOpenAI
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# ~400k chars ≈ ~100k tokens, leaving room for system prompt + response
MAX_CHUNK_CHARS = 400_000
MAX_CONCURRENT_IMAGE_CALLS = 25

SYSTEM_PROMPT = """You are a document summarizer. Given the full Markdown content of a PDF document, produce a structured summary.
Pay special attention to tables and figures — describe what they contain and why they matter.
If there are no tables or figures, return an empty array for tables_and_figures.
Be thorough but concise. Focus on the most important information."""

REFINE_PROMPT = """You are a document summarizer. You have a running summary of a long document so far, and a new section of content.
Update and refine the summary to incorporate the new content. Merge information — don't duplicate.
Pay special attention to any tables, figures, or images in the new content.
Return the complete updated summary covering everything seen so far."""

IMAGE_DESCRIBE_PROMPT = (
    "Describe this image from a PDF document in detail. "
    "If it's a chart or graph, describe the data, axes, trends, and key takeaways. "
    "If it's a diagram, describe the components and relationships. "
    "If it's a photo, describe what it shows and its relevance. "
    "Be concise but thorough."
)


class TableOrFigure(BaseModel):
    description: str
    context: str


class DocumentSummary(BaseModel):
    title: str
    executive_summary: str
    key_points: list[str]
    tables_and_figures: list[TableOrFigure]
    conclusions: str


async def _describe_single_image(
    sem: asyncio.Semaphore, client: AsyncOpenAI, img_b64: str, index: int
) -> str:
    """Describe a single image via the vision model."""
    async with sem:
        try:
            response = await client.responses.create(
                model="gpt-5-mini",
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": IMAGE_DESCRIBE_PROMPT},
                            {
                                "type": "input_image",
                                "image_url": f"data:image/png;base64,{img_b64}",
                            },
                        ],
                    }
                ],
            )
            return response.output_text or ""
        except Exception:
            logger.exception("Failed to describe image %d", index)
            return "[Image could not be described]"


async def describe_images(client: AsyncOpenAI, images_b64: list[str]) -> list[str]:
    """Send all images to the vision model concurrently and return text descriptions."""
    logger.info("Describing %d images concurrently via vision model", len(images_b64))
    sem = asyncio.Semaphore(MAX_CONCURRENT_IMAGE_CALLS)
    tasks = [
        _describe_single_image(sem, client, img_b64, i + 1)
        for i, img_b64 in enumerate(images_b64)
    ]
    return list(await asyncio.gather(*tasks))


def inject_image_descriptions(markdown: str, descriptions: list[str]) -> str:
    """Replace <!-- image --> placeholders with vision-model descriptions."""
    desc_iter = iter(descriptions)

    def replacer(match: re.Match) -> str:
        desc = next(desc_iter, None)
        if desc:
            return f"\n\n**[Image description]:** {desc}\n\n"
        return match.group(0)

    return re.sub(r"<!--\s*image\s*-->", replacer, markdown)


def _split_into_sections(markdown: str) -> list[str]:
    """Split markdown by headings, preserving tables and figures intact."""
    parts = re.split(r"(?=^#{1,3}\s)", markdown, flags=re.MULTILINE)
    return [p for p in parts if p.strip()]


def _split_large_section(section: str, max_chars: int) -> list[str]:
    """Split an oversized section by paragraphs into sub-chunks under max_chars."""
    paragraphs = section.split("\n\n")
    sub_chunks: list[str] = []
    current = ""
    for para in paragraphs:
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) > max_chars and current:
            sub_chunks.append(current)
            current = para
        else:
            current = candidate
    if current:
        sub_chunks.append(current)
    return sub_chunks


def _build_chunks(sections: list[str], max_chars: int) -> list[str]:
    """Group sections into chunks that fit within max_chars.

    Sections larger than max_chars are split by paragraph boundaries.
    """
    chunks: list[str] = []
    current = ""

    for section in sections:
        if len(section) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_large_section(section, max_chars))
        elif current and len(current) + len(section) > max_chars:
            chunks.append(current)
            current = section
        else:
            current += section

    if current:
        chunks.append(current)

    return chunks


async def _call_openai(
    client: AsyncOpenAI,
    system: str,
    user: str,
) -> DocumentSummary:
    response = await client.responses.parse(
        model="gpt-5-mini",
        instructions=system,
        input=[{"role": "user", "content": user}],
        text_format=DocumentSummary,
    )
    return response.output_parsed


async def summarize_markdown(
    markdown: str, images_b64: list[str] | None = None
) -> str:
    """Send markdown to OpenAI and return the structured summary as a JSON string.

    If images are provided, describes each via the vision model and injects
    the descriptions into the markdown before summarization.

    For documents that fit in a single context window, makes one call.
    For larger documents, uses iterative refinement.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set")

    client = AsyncOpenAI(api_key=api_key)

    # Describe images and inject into markdown
    if images_b64:
        logger.info("Describing %d images via vision model", len(images_b64))
        descriptions = await describe_images(client, images_b64)
        markdown = inject_image_descriptions(markdown, descriptions)

    # Small enough for a single call
    if len(markdown) <= MAX_CHUNK_CHARS:
        result = await _call_openai(client, SYSTEM_PROMPT, markdown)
        return result.model_dump_json()

    # Split into section-aware chunks
    sections = _split_into_sections(markdown)
    chunks = _build_chunks(sections, MAX_CHUNK_CHARS)
    logger.info(
        "Document split into %d chunks for iterative summarization", len(chunks)
    )

    # Summarize first chunk
    summary = await _call_openai(client, SYSTEM_PROMPT, chunks[0])

    # Iteratively refine with remaining chunks
    for i, chunk in enumerate(chunks[1:], start=2):
        logger.info("Refining summary with chunk %d/%d", i, len(chunks))
        user_content = (
            f"## Current Summary\n\n{summary.model_dump_json()}\n\n"
            f"## New Document Section\n\n{chunk}"
        )
        summary = await _call_openai(client, REFINE_PROMPT, user_content)

    return summary.model_dump_json()
