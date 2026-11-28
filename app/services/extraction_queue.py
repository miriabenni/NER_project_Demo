"""In-process asyncio queue for background entity extraction."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.models.entity import ExtractionTask

logger = logging.getLogger(__name__)

Processor = Callable[[int, str, Any, str], Awaitable[int]]


class ExtractionQueue:
    """Single-worker queue that serialises extraction across tenants.

    The pipeline getter is called for each task so the pipeline can be supplied
    by application state at runtime (and replaced by a fake in tests).
    """

    def __init__(
        self,
        pipeline_getter: Callable[[], Any] | None = None,
        processor: Processor | None = None,
    ) -> None:
        self._queue: asyncio.Queue[ExtractionTask] = asyncio.Queue()
        self._worker: asyncio.Task[None] | None = None
        self._pipeline_getter = pipeline_getter or (lambda: None)
        from app.services.extraction import process_document

        self._processor = processor or process_document

    @property
    def running(self) -> bool:
        return self._worker is not None and not self._worker.done()

    @property
    def pending(self) -> int:
        return self._queue.qsize()

    async def start(self) -> None:
        """Start the worker if it is not already running."""
        if not self.running:
            self._worker = asyncio.create_task(self._run(), name="extraction-worker")

    async def enqueue(self, task: ExtractionTask) -> None:
        """Queue one document for extraction."""
        await self._queue.put(task)

    async def drain(self) -> None:
        """Wait until every queued task has finished (used by tests)."""
        await self._queue.join()

    async def stop(self) -> None:
        """Cancel the worker and leave the queue reusable."""
        if self._worker is not None:
            self._worker.cancel()
            try:
                await self._worker
            except asyncio.CancelledError:
                pass
            self._worker = None

    async def _run(self) -> None:
        while True:
            task = await self._queue.get()
            try:
                pipeline = self._pipeline_getter()
                await self._processor(
                    task.document_id, task.tenant_id, pipeline, task.model_name
                )
            except Exception:
                logger.exception(
                    "Unhandled extraction worker failure",
                    extra={"operation": "extraction_error",
                           "tenant_id": task.tenant_id,
                           "document_id": task.document_id},
                )
            finally:
                self._queue.task_done()
