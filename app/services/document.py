"""Document service — upload, text extraction, and listing."""

import logging
from pathlib import Path

import aiosqlite
import fitz  # PyMuPDF

from app.config import Settings
from app.database.connection import execute_insert, execute_query, get_connection
from app.models.document import DocumentUpload

logger = logging.getLogger(__name__)


async def save_document(
    tenant_id: str,
    filename: str,
    content: bytes,
    fmt: str,
    settings: Settings,
) -> DocumentUpload:
    """Save an uploaded document to disk and create a DB record.

    Args:
        tenant_id: The tenant that owns this document.
        filename: The original filename.
        content: The file content as bytes.
        fmt: The file format ('txt' or 'pdf').
        settings: Application settings (for upload_dir).

    Returns:
        A DocumentUpload model with the created record.

    Raises:
        ValueError: If the file format is invalid.
    """
    # Determine storage path
    upload_dir = Path(settings.upload_dir) / tenant_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / filename

    # Write file to disk
    file_path.write_bytes(content)

    # Create DB record
    size_bytes = len(content)
    document_id = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, storage_path, processing_status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (tenant_id, filename, fmt, size_bytes, str(file_path), "uploaded"),
    )

    logger.info(
        "Saved document %s for tenant %s (%d bytes)",
        filename,
        tenant_id,
        size_bytes,
    )

    return DocumentUpload(
        id=document_id,
        tenant_id=tenant_id,
        filename=filename,
        format=fmt,
        size_bytes=size_bytes,
        processing_status="uploaded",
    )


async def list_documents(
    tenant_id: str,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """List documents for a tenant with pagination.

    Args:
        tenant_id: The tenant whose documents to list.
        limit: Maximum number of documents to return (default 50).
        offset: Number of documents to skip (default 0).

    Returns:
        A dict with 'documents' (list of dicts), 'total' (int count), 'limit' and 'offset'.
    """
    # Clamp limit
    limit = min(max(1, limit), 100)

    # Get total count
    count_rows = await execute_query(
        "SELECT COUNT(*) as cnt FROM documents WHERE tenant_id = ?",
        (tenant_id,),
    )
    total = count_rows[0]["cnt"] if count_rows else 0

    # Get paginated documents
    rows = await execute_query(
        "SELECT id, tenant_id, filename, format, size_bytes, processing_status "
        "FROM documents WHERE tenant_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
        (tenant_id, limit, offset),
    )

    documents = []
    for row in rows:
        documents.append(
            {
                "id": row["id"],
                "tenant_id": row["tenant_id"],
                "filename": row["filename"],
                "format": row["format"],
                "size_bytes": row["size_bytes"],
                "processing_status": row["processing_status"],
            }
        )

    return {
        "documents": documents,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


async def extract_text(file_path: str, fmt: str) -> str:
    """Extract text from a document file.

    Args:
        file_path: Path to the document file.
        fmt: The file format ('txt' or 'pdf').

    Returns:
        The extracted text content.

    Raises:
        ValueError: If the file format is unsupported.
    """
    if fmt == "txt":
        return Path(file_path).read_text(encoding="utf-8")
    elif fmt == "pdf":
        doc = fitz.open(file_path)
        text_parts = [page.get_text() for page in doc]
        doc.close()
        return "\n".join(text_parts)
    else:
        raise ValueError(f"Unsupported format for text extraction: {fmt}")


async def validate_pdf_has_text_layer(file_path: str) -> bool:
    """Check if a PDF has an extractable text layer.

    Args:
        file_path: Path to the PDF file.

    Returns:
        True if the PDF has a text layer (at least one page with non-empty text),
        False if it appears to be a scanned document.
    """
    try:
        doc = fitz.open(file_path)
        for page in doc:
            text = page.get_text().strip()
            if text:
                doc.close()
                return True
        doc.close()
        return False
    except Exception as e:
        logger.warning("Failed to check text layer for %s: %s", file_path, e)
        return False
