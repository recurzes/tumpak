"""Sends one deliberate error to Sentry: `SENTRY_DSN=... uv run python -m scripts.sentry_check`.

It goes through the same setup and scrubbing as the API and worker, so it shows up in Sentry as a
`RuntimeError` with its stack trace but no message.
"""

import sentry_sdk

from app.config import Settings
from app.observability import setup


def main() -> None:
    settings = Settings()
    if not settings.sentry_dsn:
        raise SystemExit("Set SENTRY_DSN first.")
    setup(settings)
    try:
        raise RuntimeError("Deliberate Sentry check")
    except RuntimeError as error:
        event_id = sentry_sdk.capture_exception(error)
    sentry_sdk.flush()
    print(f"Sent event {event_id}. Look for a RuntimeError in Sentry.")


if __name__ == "__main__":
    main()
