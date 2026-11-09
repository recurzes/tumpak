"""The only way to create a user. Usage:

uv run python -m scripts.create_user EMAIL --role admin [--tenant "Demo Tenant"]

Asks for the password, so it never lands in the shell history.
"""

import argparse
import getpass

from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import Settings
from app.domain import UserRole
from app.ingest import DEMO_TENANT_NAME
from app.models import Tenant, User


def create_user(session: Session, tenant_name: str, email: str, password: str, role: str) -> User:
    """Creates the tenant too if it doesn't exist yet, since there is no onboarding screen."""
    tenant = session.scalar(select(Tenant).where(Tenant.name == tenant_name))
    if tenant is None:
        tenant = Tenant(name=tenant_name)
        session.add(tenant)
        session.flush()
    user = User(
        tenant_id=tenant.id,
        email=email.strip().lower(),
        password_hash=hash_password(password),
        role=UserRole(role),
    )
    session.add(user)
    session.flush()
    return user


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Tumpak user.")
    parser.add_argument("email")
    parser.add_argument("--role", choices=list(UserRole), required=True)
    parser.add_argument("--tenant", default=DEMO_TENANT_NAME)
    args = parser.parse_args()

    password = getpass.getpass("Password: ")
    if len(password) < 8:
        raise SystemExit("Password must be at least 8 characters")
    if getpass.getpass("Again: ") != password:
        raise SystemExit("Passwords don't match")

    engine = create_engine(Settings().database_url)
    try:
        with Session(engine) as session, session.begin():
            user = create_user(session, args.tenant, args.email, password, args.role)
            print(f"Created {user.role} {user.email} (id {user.id}) in {args.tenant!r}")
    except IntegrityError:
        raise SystemExit(f"A user with email {args.email!r} already exists") from None
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
