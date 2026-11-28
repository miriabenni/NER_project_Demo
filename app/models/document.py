"""Pydantic schemas for documents."""

from pydantic import BaseModel, Field


class DocumentUpload(BaseModel):
    """Schema for a document upload response."""

    id: int | None = Field(None, description="Database document id")
    tenant_id: str
    filename: str
    format: str = Field(..., pattern="^(txt|pdf)$")
    size_bytes: int
    processing_status: str = Field("uploaded", pattern="^(uploaded|extracting|complete|error)$")


class DocumentList(BaseModel):
    """Paginated document list response."""

    documents: list[DocumentUpload]
    total: int
    page: int = 1
    page_size: int = 20
