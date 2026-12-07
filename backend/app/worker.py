"""ARQ worker. Run with `uv run arq app.worker.WorkerSettings`."""

import asyncio
from datetime import UTC, datetime
from typing import Any

import structlog
from arq import Retry, cron
from arq.connections import RedisSettings
from sqlalchemy import create_engine

from app.config import Settings
from app.domain import InvoiceStatus
from app.extraction import get_extractor
from app.extraction_job import mark_failed, run_extraction
from app.match_job import run_match
from app.observability import setup
from app.storage import DiskStorage
from app.sweeper import sweep

# At import, before arq builds the worker, so Sentry can hook into its jobs.
setup(Settings())
log = structlog.get_logger()

# The first attempt plus 3 retries, waiting 5, 10 and 20 seconds.
MAX_TRIES = 4
BACKOFF_SECONDS = 5


async def startup(ctx: dict[str, Any]) -> None:
    settings = Settings()
    # Pre-ping replaces connections Neon dropped while its compute was suspended.
    ctx["engine"] = create_engine(settings.database_url, pool_pre_ping=True)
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
        # In the same job, so a failed match is retried and an invoice never sits in extracted.
        if status == InvoiceStatus.EXTRACTED:
            status = await asyncio.to_thread(run_match, ctx["engine"], invoice_id)
    except Exception as error:
        # The type only: a message could quote the invoice.
        reason = type(error).__name__
        if ctx["job_try"] < MAX_TRIES:
            log.warning(
                "extraction_attempt_failed",
                invoice_id=invoice_id,
                attempt=ctx["job_try"],
                error=reason,
            )
            raise Retry(defer=BACKOFF_SECONDS * 2 ** (ctx["job_try"] - 1)) from error
        status = await asyncio.to_thread(mark_failed, ctx["engine"], invoice_id, reason)
    log.info("invoice_status", invoice_id=invoice_id, status=status)


async def rematch_invoice(ctx: dict[str, Any], invoice_id: int) -> None:
    status = await asyncio.to_thread(run_match, ctx["engine"], invoice_id)
    log.info("invoice_rematched", invoice_id=invoice_id, status=status)


async def sweep_invoices(ctx: dict[str, Any]) -> None:
    requeued = await asyncio.to_thread(sweep, ctx["engine"], datetime.now(UTC))
    for invoice_id in requeued:
        log.warning("invoice_requeued", invoice_id=invoice_id, reason="stuck_in_processing")
        await ctx["redis"].enqueue_job("extract_invoice", invoice_id)


class WorkerSettings:
    functions = [extract_invoice, rematch_invoice]
    cron_jobs = [cron(sweep_invoices, minute=set(range(0, 60, 5)))]
    on_startup = startup
    on_shutdown = shutdown
    max_tries = MAX_TRIES
    redis_settings = RedisSettings.from_dsn(Settings().redis_url)
