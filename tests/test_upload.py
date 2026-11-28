"""Tests for document upload — validation, format checks, and text layer."""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from app.config import Settings
from app.services.tenant import seed_all_tenants
from app.api.tenants import set_settings
from app.middleware.auth import StubAuthMiddleware


@pytest.fixture
def settings():
    return Settings({
        "server_port": 8000,
        "database_path": "data/entities.db",
        "upload_dir": "data/uploads",
        "max_upload_size_mb": 10,
        "model_name": "dslim/bert-base-NER",
        "test_users": {
            "tenantA": [
                {"username": "admin_a", "role": "admin"},
                {"username": "user_a", "role": "user"},
            ],
        },
    })


@pytest_asyncio.fixture
async def app_client(inmem_db, settings):
    """Create app with seeded tenants for upload tests."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    return TestClient(app)


@pytest.mark.asyncio
async def test_upload_txt_success(inmem_db, settings):
    """Upload a valid TXT file returns 201 with document details."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.post(
        "/api/documents/upload",
        files={"file": ("test.txt", b"Hello World", "text/plain")},
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "test.txt"
    assert data["format"] == "txt"
    assert data["processing_status"] == "uploaded"
    assert data["size_bytes"] == 11


@pytest.mark.asyncio
async def test_upload_pdf_success(inmem_db, settings):
    """Upload a valid PDF with text layer returns 201."""
    import main as main_module
    import fitz

    await seed_all_tenants(settings)

    # Create a PDF with text layer
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hello PDF World")
    pdf_bytes = doc.tobytes()
    doc.close()

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.post(
        "/api/documents/upload",
        files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "test.pdf"
    assert data["format"] == "pdf"


@pytest.mark.asyncio
async def test_upload_oversized_file_rejected(inmem_db, settings):
    """File over 10 MB is rejected with 400."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    large_content = b"x" * (11 * 1024 * 1024)  # 11 MB
    response = client.post(
        "/api/documents/upload",
        files={"file": ("large.txt", large_content, "text/plain")},
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 400
    assert "size" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_upload_unsupported_format_rejected(inmem_db, settings):
    """DOCX file is rejected with 400."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.post(
        "/api/documents/upload",
        files={"file": ("document.docx", b"fake docx content", "application/octet-stream")},
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 400
    assert "format" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_upload_scanned_pdf_rejected(inmem_db, settings):
    """PDF without text layer is rejected with 400."""
    import main as main_module
    import fitz

    await seed_all_tenants(settings)

    # Create a PDF with only an image (no text layer)
    doc = fitz.open()
    page = doc.new_page()
    # Insert a simple rectangle instead of text
    page.draw_rect((72, 72, 200, 100))
    # Ensure no text
    pdf_bytes = doc.tobytes()
    doc.close()

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.post(
        "/api/documents/upload",
        files={"file": ("scanned.pdf", pdf_bytes, "application/pdf")},
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 400
    assert "text layer" in response.json()["detail"].lower()
