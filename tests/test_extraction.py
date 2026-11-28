"""Tests for background NER extraction, filtering, persistence and isolation."""

import logging
import sys
import time
import types
from datetime import datetime, timezone
from pathlib import Path

import fitz
import httpx
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

import main as main_module
from app.api.tenants import set_settings
from app.config import Settings
from app.database.connection import execute_insert, execute_query, execute_write
from app.middleware.auth import StubAuthMiddleware
from app.models.entity import ExtractedEntity, ExtractionTask
from app.services.extraction import (
    deduplicate_entities,
    get_enabled_entity_types,
    normalise_entity_label,
    process_document,
    read_document_text,
    run_inference,
    split_text_windows,
)
from app.services.extraction_queue import ExtractionQueue
from app.services.tenant import seed_all_tenants


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _fake_pipeline(entities: list[dict]) -> callable:
    """Return a pipeline stub that emits the supplied spans for any input."""

    def pipeline(text: str) -> list[dict]:
        return [dict(item) for item in entities]

    return pipeline


def _labelled_pipeline(labels: list[tuple[str, str, float]]) -> callable:
    """Return a stub that locates each labelled word in the input text."""

    def pipeline(text: str) -> list[dict]:
        found = []
        for word, label, score in labels:
            start = text.find(word)
            if start != -1:
                found.append({
                    "entity": label,
                    "score": score,
                    "start": start,
                    "end": start + len(word),
                })
        return found

    return pipeline


# --- 1. Entity models and inference adapter ---------------------------------


def test_extracted_entity_schema_requires_all_attributes():
    entity = ExtractedEntity(
        document_id=7,
        tenant_id="tenantA",
        matched_text="John Smith",
        entity_type="PER",
        confidence=0.97,
        start_position=152,
        end_position=162,
        model_name="dslim/bert-base-NER",
        extraction_timestamp=_utc_now(),
    )
    assert entity.entity_type == "PER"
    assert entity.end_position - entity.start_position == len("John Smith")
    assert entity.model_name == "dslim/bert-base-NER"
    assert entity.extraction_timestamp is not None

    with pytest.raises(ValueError):
        ExtractedEntity(
            document_id=7,
            tenant_id="tenantA",
            matched_text="X",
            entity_type="UNKNOWN",
            confidence=0.5,
            start_position=0,
            end_position=1,
        )


def test_extraction_task_schema_carries_tenant_context():
    task = ExtractionTask(document_id=3, tenant_id="tenantA")
    assert task.document_id == 3
    assert task.tenant_id == "tenantA"
    assert task.model_name == "dslim/bert-base-NER"

    with pytest.raises(ValueError):
        ExtractionTask(document_id=3, tenant_id="")


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("B-PER", "PER"),
        ("I-ORG", "ORG"),
        ("LOC", "LOC"),
        ("B-MISC", "MISC"),
        ("O", None),
        ("B-UNKNOWN", None),
        ("", None),
    ],
)
def test_normalise_entity_label(label, expected):
    assert normalise_entity_label(label) == expected


def test_deduplicate_overlapping_spans_keeps_highest_confidence():
    entities = [
        {"matched_text": "John", "entity_type": "PER", "confidence": 0.7,
         "start_position": 0, "end_position": 4},
        {"matched_text": "John Smith", "entity_type": "PER", "confidence": 0.97,
         "start_position": 0, "end_position": 10},
    ]
    result = deduplicate_entities(entities)
    assert len(result) == 1
    assert result[0]["matched_text"] == "John Smith"
    assert result[0]["confidence"] == 0.97


def test_run_inference_filters_disabled_types_and_normalises_labels():
    text = "Ada works at Acme in Paris."
    pipeline = _fake_pipeline([
        {"entity": "B-PER", "score": 0.9, "start": 0, "end": 3},
        {"entity": "B-ORG", "score": 0.8, "start": 14, "end": 18},
        {"entity": "B-LOC", "score": 0.7, "start": 22, "end": 27},
        {"entity": "O", "score": 0.6, "start": 0, "end": 3},
    ])
    result = run_inference(text, pipeline, enabled_types={"PER", "ORG"})
    assert {e["entity_type"] for e in result} == {"PER", "ORG"}
    assert result[0]["matched_text"] == "Ada"


def test_long_document_windows_preserve_absolute_offsets():
    text = ("x " * 700) + "Acme" + (" y" * 700)
    target = text.index("Acme")

    def pipeline(window: str) -> list[dict]:
        index = window.find("Acme")
        if index == -1:
            return []
        return [{"entity": "B-ORG", "score": 0.99,
                 "start": index, "end": index + 4}]

    windows = split_text_windows(text)
    assert len(windows) > 1
    result = run_inference(text, pipeline, enabled_types={"ORG"})
    assert len(result) == 1
    assert result[0]["matched_text"] == "Acme"
    assert result[0]["start_position"] == target
    assert result[0]["end_position"] == target + 4


# --- 2. Extraction service and persistence ----------------------------------


@pytest_asyncio.fixture
async def extraction_env(inmem_db, tmp_path):
    """Seed tenants with a temp database and a temp upload directory."""
    settings = Settings({
        "server_port": 8000,
        "database_path": str(inmem_db),
        "upload_dir": str(tmp_path / "uploads"),
        "max_upload_size_mb": 10,
        "model_name": "dslim/bert-base-NER",
        "test_users": {
            "tenantA": [{"username": "admin_a", "role": "admin"}],
            "tenantB": [{"username": "admin_b", "role": "admin"}],
        },
    })
    await seed_all_tenants(settings)
    return settings, tmp_path


def build_app(settings, pipeline):
    """Build a test app with a fake pre-loaded pipeline."""
    app = main_module.create_app()
    app.state.settings = settings
    app.state.ner_pipeline = pipeline
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)
    return app


async def insert_document(tmp_path, tenant_id, filename, text, status="uploaded", fmt="txt"):
    """Create a document row backed by a temp file and return its id and path."""
    path = tmp_path / f"{tenant_id}-{filename}"
    path.write_text(text, encoding="utf-8") if fmt == "txt" else path.write_bytes(text)
    document_id = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, storage_path, processing_status) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (tenant_id, filename, fmt, path.stat().st_size, str(path), status),
    )
    return document_id, str(path)


async def restrict_types(tenant_id, types):
    """Replace a tenant's enabled entity types."""
    await execute_write("DELETE FROM tenant_entity_types WHERE tenant_id = ?", (tenant_id,))
    for entity_type in types:
        await execute_insert(
            "INSERT INTO tenant_entity_types (tenant_id, entity_type, display_label) "
            "VALUES (?, ?, ?)",
            (tenant_id, entity_type, entity_type),
        )


@pytest.mark.asyncio
async def test_enabled_types_default_to_all_and_respect_tenant_scope(extraction_env):
    settings, tmp_path = extraction_env
    assert await get_enabled_entity_types("tenantA") == {"PER", "ORG", "LOC", "MISC"}
    await restrict_types("tenantA", {"ORG", "PER"})
    assert await get_enabled_entity_types("tenantA") == {"ORG", "PER"}
    assert await get_enabled_entity_types("tenantB") == {"PER", "ORG", "LOC", "MISC"}


@pytest.mark.asyncio
async def test_read_document_text_from_txt_and_pdf(tmp_path):
    txt_path = tmp_path / "sample.txt"
    txt_path.write_text("Hello Ada", encoding="utf-8")
    assert read_document_text(str(txt_path), "txt") == "Hello Ada"

    pdf_path = tmp_path / "sample.pdf"
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Hello Acme")
    pdf.save(str(pdf_path))
    pdf.close()
    assert "Hello Acme" in read_document_text(str(pdf_path), "pdf")

    with pytest.raises(ValueError):
        read_document_text(str(txt_path), "docx")


@pytest.mark.asyncio
async def test_process_document_filters_and_persists_full_attributes(extraction_env):
    settings, tmp_path = extraction_env
    await restrict_types("tenantA", {"ORG", "PER"})
    document_id, _ = await insert_document(
        tmp_path, "tenantA", "contract.txt", "Ada works at Acme in Paris.", "extracting"
    )
    pipeline = _labelled_pipeline([
        ("Ada", "B-PER", 0.97),
        ("Acme", "B-ORG", 0.88),
        ("Paris", "B-LOC", 0.80),
        ("Paris", "B-MISC", 0.70),
    ])

    count = await process_document(document_id, "tenantA", pipeline)

    assert count == 2
    rows = await execute_query(
        "SELECT * FROM extracted_entities WHERE document_id = ? AND tenant_id = ?",
        (document_id, "tenantA"),
    )
    assert {row["entity_type"] for row in rows} == {"PER", "ORG"}
    entity = next(row for row in rows if row["entity_type"] == "PER")
    assert entity["matched_text"] == "Ada"
    assert entity["confidence"] == pytest.approx(0.97)
    assert entity["start_position"] == 0
    assert entity["end_position"] == 3
    assert entity["model_name"] == "dslim/bert-base-NER"
    assert entity["extraction_timestamp"]
    status = await execute_query(
        "SELECT processing_status FROM documents WHERE id = ? AND tenant_id = ?",
        (document_id, "tenantA"),
    )
    assert status[0]["processing_status"] == "complete"


@pytest.mark.asyncio
async def test_process_document_failure_marks_error_and_logs(extraction_env, caplog):
    settings, tmp_path = extraction_env
    document_id, _ = await insert_document(tmp_path, "tenantA", "bad.txt", "Ada")

    def failing_pipeline(text):
        raise RuntimeError("model unavailable")

    with caplog.at_level(logging.ERROR, logger="app.services.extraction"):
        count = await process_document(document_id, "tenantA", failing_pipeline)

    assert count == 0
    rows = await execute_query(
        "SELECT processing_status, error_message FROM documents WHERE id = ?",
        (document_id,),
    )
    assert rows[0]["processing_status"] == "error"
    assert "RuntimeError" in rows[0]["error_message"]
    entities = await execute_query(
        "SELECT * FROM extracted_entities WHERE document_id = ?", (document_id,)
    )
    assert entities == []
    errors = [r for r in caplog.records if getattr(r, "operation", None) == "extraction_error"]
    assert errors
    assert errors[0].tenant_id == "tenantA"
    assert errors[0].document_id == document_id
    assert "model unavailable" not in caplog.text


@pytest.mark.asyncio
async def test_process_document_rejects_foreign_tenant(extraction_env):
    settings, tmp_path = extraction_env
    document_id, _ = await insert_document(tmp_path, "tenantA", "private.txt", "Ada")
    pipeline = _fake_pipeline([
        {"entity": "B-PER", "score": 0.9, "start": 0, "end": 3},
    ])

    count = await process_document(document_id, "tenantB", pipeline)

    assert count == 0
    rows = await execute_query("SELECT * FROM extracted_entities", ())
    assert rows == []
    status = await execute_query(
        "SELECT processing_status FROM documents WHERE id = ?", (document_id,)
    )
    assert status[0]["processing_status"] == "uploaded"


# --- 3. Background queue and upload wiring ----------------------------------


@pytest.mark.asyncio
async def test_queue_drains_tasks_with_injected_processor():
    seen = []

    async def processor(document_id, tenant_id, pipeline, model_name):
        seen.append((document_id, tenant_id, pipeline, model_name))
        return 1

    queue = ExtractionQueue(pipeline_getter=lambda: "fake-pipeline", processor=processor)
    await queue.start()
    assert queue.running
    await queue.enqueue(ExtractionTask(document_id=1, tenant_id="tenantA"))
    await queue.enqueue(ExtractionTask(document_id=2, tenant_id="tenantB"))
    await queue.drain()
    await queue.stop()

    assert not queue.running
    assert [item[:2] for item in seen] == [(1, "tenantA"), (2, "tenantB")]
    assert all(item[2] == "fake-pipeline" for item in seen)


@pytest.mark.asyncio
async def test_upload_dispatches_task_with_authenticated_tenant(extraction_env):
    settings, tmp_path = extraction_env
    pipeline = _fake_pipeline([
        {"entity": "B-PER", "score": 0.95, "start": 0, "end": 3},
    ])
    app = build_app(settings, pipeline)
    queue = app.state.extraction_queue
    enqueued = []
    original_enqueue = queue.enqueue

    async def capture(task):
        enqueued.append(task)
        await original_enqueue(task)

    queue.enqueue = capture
    await queue.start()
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/api/documents/upload",
                files={"file": ("dispatch.txt", b"Ada works here", "text/plain")},
                headers={"X-Tenant-ID": "tenantA"},
            )
        assert response.status_code == 201
        document_id = response.json()["id"]
        assert isinstance(document_id, int)
        assert response.json()["processing_status"] == "uploaded"
        await queue.drain()
    finally:
        await queue.stop()

    assert len(enqueued) == 1
    assert enqueued[0].document_id == document_id
    assert enqueued[0].tenant_id == "tenantA"
    entities = await execute_query(
        "SELECT * FROM extracted_entities WHERE document_id = ?", (document_id,)
    )
    assert len(entities) == 1
    assert entities[0]["tenant_id"] == "tenantA"


def test_lifespan_starts_and_stops_worker(extraction_env, monkeypatch):
    settings, tmp_path = extraction_env
    pipeline = _fake_pipeline([])
    calls = []

    def fake_factory(*args, **kwargs):
        calls.append((args, kwargs))
        return pipeline

    fake_module = types.ModuleType("transformers")
    fake_module.pipeline = fake_factory
    monkeypatch.setitem(sys.modules, "transformers", fake_module)

    app = build_app(settings, pipeline)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert app.state.extraction_queue.running
    assert not app.state.extraction_queue.running
    assert calls
    assert calls[0][1]["aggregation_strategy"] == "simple"


# --- 4. Integration and performance verification ----------------------------


@pytest.mark.asyncio
async def test_upload_to_extraction_filters_and_isolates_tenants(extraction_env):
    settings, tmp_path = extraction_env
    await restrict_types("tenantA", {"ORG", "PER"})
    pipeline = _labelled_pipeline([
        ("Ada", "B-PER", 0.9),
        ("Acme", "B-ORG", 0.8),
        ("Paris", "B-LOC", 0.7),
    ])
    app = build_app(settings, pipeline)
    queue = app.state.extraction_queue
    await queue.start()
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            first = await client.post(
                "/api/documents/upload",
                files={"file": ("a.txt", b"Ada works at Acme in Paris", "text/plain")},
                headers={"X-Tenant-ID": "tenantA"},
            )
            second = await client.post(
                "/api/documents/upload",
                files={"file": ("b.txt", b"Ada works at Acme in Paris", "text/plain")},
                headers={"X-Tenant-ID": "tenantB"},
            )
        assert first.status_code == 201
        assert second.status_code == 201
        await queue.drain()
    finally:
        await queue.stop()

    tenant_a_entities = await execute_query(
        "SELECT * FROM extracted_entities WHERE tenant_id = ?", ("tenantA",)
    )
    tenant_b_entities = await execute_query(
        "SELECT * FROM extracted_entities WHERE tenant_id = ?", ("tenantB",)
    )
    assert {e["entity_type"] for e in tenant_a_entities} == {"PER", "ORG"}
    assert len(tenant_b_entities) == 3
    assert all(e["document_id"] == first.json()["id"] for e in tenant_a_entities)
    assert all(e["document_id"] == second.json()["id"] for e in tenant_b_entities)
    statuses = await execute_query("SELECT processing_status FROM documents")
    assert all(row["processing_status"] == "complete" for row in statuses)


@pytest.mark.asyncio
async def test_30_second_target_with_representative_document(extraction_env):
    settings, tmp_path = extraction_env
    text = ("Ada works at Acme in Paris. " * 2800)[:75_000]
    document_id, _ = await insert_document(tmp_path, "tenantA", "large.txt", text)

    def pipeline(window: str) -> list[dict]:
        index = window.find("Ada")
        return ([{"entity": "B-PER", "score": 0.9, "start": index, "end": index + 3}]
                if index != -1 else [])

    started = time.perf_counter()
    count = await process_document(document_id, "tenantA", pipeline)
    elapsed = time.perf_counter() - started

    assert count > 0
    assert elapsed <= 30
