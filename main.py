"""Application entry point — Multi-Tenant Entity Extraction Service.

Loads config, initializes database, pre-loads NER pipeline,
sets up middleware, registers endpoints, and starts uvicorn.
"""

import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles

from app.config import Settings, load_config, parse_args
from app.database.connection import init_connection_pool
from app.database.schema import init_db
from app.logging_config import setup_logging
from app.middleware.auth import StubAuthMiddleware
from app.services.tenant import seed_all_tenants

logger = logging.getLogger(__name__)

# Global pipeline reference — set during startup
ner_pipeline = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown."""
    global ner_pipeline

    settings: Settings = app.state.settings

    # 1. Initialize database connection pool
    await init_connection_pool(settings.database_path)
    logger.info("Database connection pool initialized")

    # 2. Initialize schema
    await init_db()
    logger.info("Database schema initialized")

    # 3. Seed test tenants and users
    await seed_all_tenants(settings)
    logger.info("Tenants and users seeded")

    # 4. Pre-load NER model
    logger.info("Loading NER model: %s", settings.model_name)
    try:
        from transformers import pipeline as hf_pipeline

        ner_pipeline = hf_pipeline(
            "ner",
            model=settings.model_name,
            # ``cache_dir`` belongs to the model's from_pretrained loader,
            # not TokenClassificationPipeline. Pass it through model_kwargs.
            model_kwargs={"cache_dir": settings.model_cache_dir},
            aggregation_strategy="simple",
        )
        logger.info("NER model loaded successfully from %s", settings.model_cache_dir)
    except Exception as e:
        logger.error("Failed to load NER model: %s", e, exc_info=True)
        # Don't fail startup — extraction will fail at request time
        ner_pipeline = None

    app.state.ner_pipeline = ner_pipeline

    # 5. Start the background extraction worker
    queue = getattr(app.state, "extraction_queue", None)
    if queue is not None:
        await queue.start()
    logger.info("Application startup complete")

    yield

    # Shutdown
    logger.info("Application shutting down")
    if queue is not None:
        await queue.stop()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Multi-Tenant Entity Extraction Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Health endpoint (no auth)
    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    # Include tenant API router
    from app.api.tenants import router as tenants_router, set_settings as set_tenant_settings
    app.include_router(tenants_router)

    # Include document API router
    from app.api.documents import router as documents_router
    app.include_router(documents_router)

    # Include entity review API router
    from app.api.entities import router as entities_router
    app.include_router(entities_router)

    # Serve the single-page application shell (no tenant data in the page)
    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(Path("static") / "index.html")

    # In-process extraction queue (worker started in the lifespan)
    from app.services.extraction_queue import ExtractionQueue
    app.state.extraction_queue = ExtractionQueue(
        pipeline_getter=lambda: getattr(app.state, "ner_pipeline", None)
    )

    # Mount static files
    static_dir = Path("static")
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory="static"), name="static")

    return app


def main() -> None:
    """Main entry point — parse args, load config, create app, start server."""
    args = parse_args()
    settings = load_config(args.config)

    # Setup structured logging
    setup_logging()

    # Create the app and store settings
    app = create_app()
    app.state.settings = settings

    # Wire settings into the tenants API dependency
    from app.api.tenants import set_settings as set_tenant_settings
    set_tenant_settings(settings)

    # Add auth middleware (wraps the app)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    # Start the server
    import uvicorn

    logger.info(
        "Starting server on port %d",
        settings.server_port,
    )
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.server_port,
        log_level="warning",  # Our JSON logger handles info+
    )


if __name__ == "__main__":
    main()
