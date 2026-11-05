"""ARQ worker. Run with `uv run arq app.worker.WorkerSettings`."""

import asyncio
import logging
from typing import Any

from arq import Retry
from arq.connections import RedisSettings
from sqlalchemy import create_engine

from app.config import Settings
from app.extraction import get_extractor
from app.extraction_job import mark_failed, run_extraction
from app.storage import DiskStorage

# Under arq's logger, because the arq command only sets up output for that one.
logger = logging.getLogger("arq.tumpak")

# The first attempt plus 3 retries, waiting 5, 10 and 20 seconds.
MAX_TRIES = 4
BACKOFF_SECONDS = 5


async def startup(ctx: dict[str, Any]) -> None:
    settings = Settings()
    ctx["engine"] = create_engine(settings.database_url)
    ctx["storage"] = DiskStorage(settings.storage_dir)
    ctx["extractor"] = get_extractor(settings)


async def shutdown(ctx: dict[str, Any]) -> None:
    ctx["engine"].dispose()


async def extract_invoice(ctx: dict[str, Any], invoice_id: int) -> None:
    try:
        # The pipeline blocks (PDF, OCR, HTTP, database), so it runs off the event loop.
        status = await asyncio.to_thread(
            run_extraction, ctx["engine"], ctx["storage"], ctx["extractor"], invoice_id
        )
    except Exception as error:
        # The type only: a message could quote the invoice.
        reason = type(error).__name__
        if ctx["job_try"] < MAX_TRIES:
            logger.warning("invoice %s attempt %s failed: %s", invoice_id, ctx["job_try"], reason)
            raise Retry(defer=BACKOFF_SECONDS * 2 ** (ctx["job_try"] - 1)) from error
        status = await asyncio.to_thread(mark_failed, ctx["engine"], invoice_id, reason)
    logger.info("invoice %s is %s", invoice_id, status)


class WorkerSettings:
    functions = [extract_invoice]
    on_startup = startup
    on_shutdown = shutdown
    max_tries = MAX_TRIES
    redis_settings = RedisSettings.from_dsn(Settings().redis_url)
