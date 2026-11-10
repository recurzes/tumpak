"""Adds vendors to a tenant, since there is no vendor screen yet. Safe to re-run. Usage:

uv run python -m scripts.add_vendors --tenant "E2E" "Bagong Araw Trading" "Silangan Hardware Supply"
"""

import argparse

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.imports import upsert
from app.models import Tenant, Vendor


def main() -> None:
    parser = argparse.ArgumentParser(description="Add vendors to a tenant.")
    parser.add_argument("names", nargs="+")
    parser.add_argument("--tenant", required=True)
    args = parser.parse_args()

    engine = create_engine(Settings().database_url)
    try:
        with Session(engine) as session, session.begin():
            tenant_id = session.scalar(select(Tenant.id).where(Tenant.name == args.tenant))
            if tenant_id is None:
                raise SystemExit(f"No tenant {args.tenant!r}; create_user makes one")
            rows = [{"tenant_id": tenant_id, "name": name.strip()} for name in args.names]
            upsert(session, Vendor, rows, ["tenant_id", "name"])
            print(f"{len(rows)} vendors in {args.tenant!r}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
