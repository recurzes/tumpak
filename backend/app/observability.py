"""JSON logs and Sentry, set up the same way for the API and the worker.

The rule for every log call and error report: ids, statuses and error types only. Never amounts,
vendor names or exception messages, since a message can quote an invoice (a database error repeats
the row it refused).
"""

from typing import Any

import sentry_sdk
import structlog

from app.config import Settings

SENTRY_OPTIONS: dict[str, Any] = {
    # The defaults would send request bodies and every frame's local variables: invoice content.
    "send_default_pii": False,
    "include_local_variables": False,
    "max_request_body_size": "never",
    # Breadcrumbs repeat third-party log lines, which can quote an exception message.
    "max_breadcrumbs": 0,
}


def scrub(event: dict[str, Any], hint: dict[str, Any]) -> dict[str, Any]:
    """Keeps the error type and stack trace, drops the messages."""
    for exception in event.get("exception", {}).get("values", []):
        exception["value"] = ""
    if "logentry" in event:
        # The template stays; the values formatted into it go.
        event["logentry"] = {"message": event["logentry"].get("message")}
    return event


def setup(settings: Settings) -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.JSONRenderer(),
        ]
    )
    if settings.sentry_dsn:
        sentry_sdk.init(dsn=settings.sentry_dsn, before_send=scrub, **SENTRY_OPTIONS)
