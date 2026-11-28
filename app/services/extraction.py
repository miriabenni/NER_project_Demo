"""Entity extraction service — NER adapter and tenant-scoped persistence."""

import asyncio
import logging
from collections.abc import Callable, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from app.database.connection import execute_query, execute_write, get_connection
from app.models.entity import ENTITY_TYPES, MODEL_NAME, ExtractedEntity

logger = logging.getLogger(__name__)

WINDOW_SIZE = 1200
WINDOW_OVERLAP = 200


def normalise_entity_label(label: str) -> str | None:
    """Return the bare entity type for an HF NER tag, or None for non-entities.

    Both aggregated tags ("PER") and token tags ("B-PER", "I-ORG") are accepted.
    Any other tag (including "O" and model-specific labels) is ignored.
    """
    if not label:
        return None
    bare = label.upper().split("-")[-1]
    return bare if bare in ENTITY_TYPES else None


def deduplicate_entities(entities: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the highest-confidence entity for each overlapping span."""
    kept: list[dict[str, Any]] = []
    for candidate in sorted(
        entities,
        key=lambda e: (-e["confidence"], e["start_position"], e["end_position"]),
    ):
        overlaps = any(
            candidate["start_position"] < existing["end_position"]
            and existing["start_position"] < candidate["end_position"]
            for existing in kept
        )
        if not overlaps:
            kept.append(candidate)
    return sorted(kept, key=lambda e: e["start_position"])


def split_text_windows(
    text: str,
    window_size: int = WINDOW_SIZE,
    overlap: int = WINDOW_OVERLAP,
) -> list[tuple[int, str]]:
    """Split text into overlapping windows, aligned to whitespace where possible.

    Returns (absolute_start_offset, window_text) pairs. Overlap prevents entities
    spanning a window boundary from being lost.
    """
    if window_size <= 0 or overlap < 0 or overlap >= window_size:
        raise ValueError("window_size must be positive and 0 <= overlap < window_size")
    if len(text) <= window_size:
        return [(0, text)]

    windows: list[tuple[int, str]] = []
    start = 0
    while start < len(text):
        end = min(start + window_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", max(start + 1, end - overlap), end)
            if boundary != -1:
                end = boundary + 1
        windows.append((start, text[start:end]))
        if end >= len(text):
            break
        next_start = max(start + 1, end - overlap)
        boundary = text.find(" ", next_start, end)
        if boundary != -1:
            next_start = boundary + 1
        start = next_start
    return windows


def run_inference(
    text: str,
    pipeline: Callable[[str], Any],
    enabled_types: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Run the injected NER pipeline over all windows and normalise its output.

    Pipeline output is a list of dictionaries with ``entity`` (or
    ``entity_group``), ``score``, ``start`` and ``end`` keys, as produced by
    ``pipeline("ner", aggregation_strategy="simple")``. Offsets are remapped to
    whole-document character positions; unsupported types, malformed spans and
    types the tenant has not enabled are discarded.
    """
    allowed = set(ENTITY_TYPES) if enabled_types is None else set(enabled_types)
    candidates: list[dict[str, Any]] = []

    for offset, window in split_text_windows(text):
        raw_output = pipeline(window)
        if not isinstance(raw_output, list):
            continue
        for item in raw_output:
            if not isinstance(item, dict):
                continue
            entity_type = normalise_entity_label(
                str(item.get("entity_group") or item.get("entity") or "")
            )
            if entity_type is None or entity_type not in allowed:
                continue
            try:
                start = int(item["start"]) + offset
                end = int(item["end"]) + offset
                confidence = float(item["score"])
            except (KeyError, TypeError, ValueError):
                continue
            if start < 0 or end <= start or end > len(text) or not 0.0 <= confidence <= 1.0:
                continue
            candidates.append(
                {
                    "matched_text": text[start:end],
                    "entity_type": entity_type,
                    "confidence": confidence,
                    "start_position": start,
                    "end_position": end,
                }
            )

    return deduplicate_entities(candidates)


async def get_enabled_entity_types(tenant_id: str) -> set[str]:
    """Return the tenant's enabled entity types, defaulting to all supported types.

    The tenant filter is a bound parameter so results cannot be widened by
    document contents or model output.
    """
    rows = await execute_query(
        "SELECT entity_type FROM tenant_entity_types WHERE tenant_id = ?",
        (tenant_id,),
    )
    enabled = {
        str(row["entity_type"]).upper()
        for row in rows
        if str(row["entity_type"]).upper() in ENTITY_TYPES
    }
    return enabled or set(ENTITY_TYPES)


def read_document_text(storage_path: str, fmt: str) -> str:
    """Read text from a stored TXT or PDF document (synchronous, CPU-bound)."""
    if fmt == "txt":
        return Path(storage_path).read_text(encoding="utf-8")
    if fmt == "pdf":
        document = fitz.open(storage_path)
        try:
            return "\n".join(page.get_text() for page in document)
        finally:
            document.close()
    raise ValueError(f"Unsupported format for text extraction: {fmt}")


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


async def _persist_entities(
    document_id: int,
    tenant_id: str,
    entities: Sequence[dict[str, Any]],
    model_name: str,
) -> None:
    """Atomically replace a document's entities and mark it complete."""
    conn = await get_connection()
    timestamp = _timestamp()
    try:
        await conn.execute(
            "DELETE FROM extracted_entities WHERE document_id = ? AND tenant_id = ?",
            (document_id, tenant_id),
        )
        for entity in entities:
            await conn.execute(
                "INSERT INTO extracted_entities "
                "(document_id, tenant_id, matched_text, entity_type, confidence, "
                "start_position, end_position, model_name, extraction_timestamp) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    document_id,
                    tenant_id,
                    entity["matched_text"],
                    entity["entity_type"],
                    entity["confidence"],
                    entity["start_position"],
                    entity["end_position"],
                    model_name,
                    timestamp,
                ),
            )
        await conn.execute(
            "UPDATE documents SET processing_status = 'complete', error_message = NULL "
            "WHERE id = ? AND tenant_id = ?",
            (document_id, tenant_id),
        )
        await conn.commit()
    except Exception:
        await conn.rollback()
        raise
    finally:
        await conn.close()


async def process_document(
    document_id: int,
    tenant_id: str,
    pipeline: Callable[[str], Any] | None,
    model_name: str = MODEL_NAME,
) -> int:
    """Extract, filter and persist entities for one document.

    Returns the number of stored entities. Failures mark the document as
    ``error`` with a sanitized message and are logged structurally; entity text
    is never written to logs.
    """
    if not tenant_id:
        raise ValueError("Extraction requires an authenticated tenant id")

    rows = await execute_query(
        "SELECT id, format, storage_path FROM documents WHERE id = ? AND tenant_id = ?",
        (document_id, tenant_id),
    )
    if not rows:
        logger.warning(
            "Extraction skipped: document not found for tenant",
            extra={"operation": "extraction_error", "tenant_id": tenant_id,
                   "document_id": document_id},
        )
        return 0

    log_fields = {"tenant_id": tenant_id, "document_id": document_id}
    logger.info(
        "Extraction started",
        extra={"operation": "extraction_start", **log_fields},
    )

    try:
        await execute_write(
            "UPDATE documents SET processing_status = 'extracting', error_message = NULL "
            "WHERE id = ? AND tenant_id = ?",
            (document_id, tenant_id),
        )
        document = rows[0]
        text = await asyncio.to_thread(
            read_document_text, document["storage_path"], document["format"]
        )
        if pipeline is None:
            raise RuntimeError("NER pipeline unavailable")
        enabled_types = await get_enabled_entity_types(tenant_id)
        entities = await asyncio.to_thread(
            run_inference, text, pipeline, enabled_types
        )
        await _persist_entities(document_id, tenant_id, entities, model_name)
    except Exception as exc:
        # Never log or persist potentially sensitive document content from the
        # exception; the exception type is enough to diagnose the failure.
        error_message = f"Extraction failed: {type(exc).__name__}"
        await execute_write(
            "UPDATE documents SET processing_status = 'error', error_message = ? "
            "WHERE id = ? AND tenant_id = ?",
            (error_message, document_id, tenant_id),
        )
        logger.error(
            "Extraction failed",
            extra={"operation": "extraction_error", "error_type": type(exc).__name__,
                   **log_fields},
        )
        return 0

    logger.info(
        "Extraction completed with %d entities",
        len(entities),
        extra={"operation": "extraction_end", "entity_count": len(entities),
               **log_fields},
    )
    return len(entities)
