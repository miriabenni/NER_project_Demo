"""Document upload and listing API endpoints."""

import logging
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile as FastAPIUploadFile
from starlette.requests import Request

from app.api.deps import get_tenant_id_from_request
from app.config import Settings
from app.database.connection import execute_write
from app.models.entity import ExtractionTask
from app.services.document import list_documents, save_document, validate_pdf_has_text_layer
from app.services.entity import get_document_detail
from app.api.tenants import _get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", status_code=201)
async def upload_document(
    request: Request,
    file: FastAPIUploadFile = File(...),
    settings: Settings = Depends(_get_settings),
) -> dict[str, Any]:
    """Upload a TXT or PDF document for entity extraction.

    Validates file format (txt/pdf only), file size (≤10 MB), and PDF text layer.
    Returns the document record on success.
    """
    tenant_id = get_tenant_id_from_request(request)

    # Validate filename and format
    filename = file.filename or ""
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    # Determine format from extension
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ("txt", "pdf"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed: txt, pdf",
        )

    # Read file content (streaming through memory for validation)
    content = await file.read()
    size_bytes = len(content)

    # Validate file size
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if size_bytes > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File size {size_bytes} bytes exceeds limit of {max_size} bytes ({settings.max_upload_size_mb} MB)",
        )

    # For PDF, check text layer
    if ext == "pdf":
        # Write to temp file for PyMuPDF check
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        try:
            has_text = await validate_pdf_has_text_layer(tmp_path)
            if not has_text:
                raise HTTPException(
                    status_code=400,
                    detail="PDF has no extractable text layer. Only PDFs with text layers are accepted.",
                )
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    # Save the document
    doc = await save_document(tenant_id, filename, content, ext, settings)

    # Dispatch background extraction with the authenticated tenant context.
    # The worker owns every subsequent query and filters by tenant_id itself.
    if doc.id is None:
        raise HTTPException(status_code=500, detail="Document record was not created")
    await execute_write(
        "UPDATE documents SET processing_status = 'extracting' WHERE id = ? AND tenant_id = ?",
        (doc.id, tenant_id),
    )
    queue = getattr(request.app.state, "extraction_queue", None)
    if queue is not None:
        await queue.enqueue(
            ExtractionTask(
                document_id=doc.id,
                tenant_id=tenant_id,
                model_name=settings.model_name,
            )
        )
    logger.info(
        "Document %s uploaded by tenant %s, queued for extraction",
        filename,
        tenant_id,
        extra={"operation": "extraction_queued", "tenant_id": tenant_id, "document_id": doc.id},
    )

    return {
        "id": doc.id,
        "tenant_id": doc.tenant_id,
        "filename": doc.filename,
        "format": doc.format,
        "size_bytes": doc.size_bytes,
        "processing_status": doc.processing_status,
    }


@router.get("")
async def list_documents_endpoint(
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """List documents for the authenticated tenant with pagination.

    Returns documents ordered by id descending (newest first) with total count.
    """
    tenant_id = get_tenant_id_from_request(request)

    result = await list_documents(tenant_id, limit=limit, offset=offset)
    logger.info(
        "Listed %d/%d documents for tenant %s",
        len(result["documents"]),
        result["total"],
        tenant_id,
    )
    return result


@router.get("/{document_id}")
async def get_document(
    document_id: int,
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Return a tenant-owned document with its extracted entities."""
    tenant_id = get_tenant_id_from_request(request)
    detail = await get_document_detail(document_id, tenant_id, limit=limit, offset=offset)
    if detail is None:
        logger.warning(
            "Document %s is not accessible to tenant %s",
            document_id,
            tenant_id,
            extra={
                "operation": "document_detail_denied",
                "tenant_id": tenant_id,
                "document_id": document_id,
            },
        )
        raise HTTPException(status_code=404, detail="Document not found")
    return detail
