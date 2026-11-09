import csv
import io
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import write_audit
from app.main import app
from app.models import ApiKey, Invoice, Tenant, User
from app.review import MANILA
from app.storage import DiskStorage
from tests.factories import (
    PASSWORD,
    auth_header,
    make_invoice,
    make_pdf,
    make_tenant,
    make_user,
)
from tests.test_ingest import FakeQueue

# Every route and who may call it. test_every_route_is_listed keeps this complete.
PUBLIC = {("GET", "/healthz"), ("POST", "/auth/login")}
API_KEY = {("POST", "/ingest/email")}
REVIEWER = {
    ("GET", "/me"),
    ("POST", "/invoices/upload"),
    ("GET", "/invoices"),
    ("GET", "/invoices/counts"),
    ("GET", "/invoices/1"),
    ("GET", "/invoices/1/document"),
    ("GET", "/invoices/1/audit"),
    ("POST", "/invoices/1/approve"),
    ("POST", "/invoices/1/reject"),
    ("GET", "/exports/approved.csv"),
    ("GET", "/exports/audit.csv"),
}
ADMIN = {
    ("POST", "/admin/imports/purchase-orders"),
    ("POST", "/admin/imports/receipts"),
    ("POST", "/admin/api-keys"),
}


@pytest.fixture
def client(engine, tmp_path, monkeypatch) -> TestClient:
    # raising=False: monkeypatch's undo deletes State attributes, so a later test finds none.
    monkeypatch.setattr(app.state, "engine", engine, raising=False)
    monkeypatch.setattr(app.state, "storage", DiskStorage(tmp_path), raising=False)
    monkeypatch.setattr(app.state, "queue", FakeQueue(), raising=False)
    return TestClient(app)


@pytest.fixture
def users(engine) -> dict[str, User]:
    """A reviewer and an admin in tenant A, and a reviewer in tenant B."""
    with Session(engine) as session, session.begin():
        a, b = make_tenant(session, "Tenant A"), make_tenant(session, "Tenant B")
        users = {
            "reviewer": make_user(session, a, "reviewer", "Clerk@Example.com"),
            "admin": make_user(session, a, "admin"),
            "other_tenant": make_user(session, b, "reviewer"),
        }
        session.expunge_all()
    return users


def test_login_then_me_returns_the_role(client, users):
    response = client.post("/auth/login", json={"email": "clerk@example.com", "password": PASSWORD})

    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["role"] == "reviewer"
    assert me["email"] == "clerk@example.com"
    assert me["tenant_id"] == users["reviewer"].tenant_id


def test_email_is_matched_case_insensitively(client, users):
    response = client.post(
        "/auth/login", json={"email": " CLERK@example.com", "password": PASSWORD}
    )

    assert response.status_code == 200


def test_wrong_password_and_unknown_email_get_the_same_error(client, users):
    wrong = client.post("/auth/login", json={"email": "clerk@example.com", "password": "nope"})
    unknown = client.post("/auth/login", json={"email": "who@example.com", "password": "nope"})

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_passwords_are_stored_as_argon2_hashes(users):
    assert users["reviewer"].password_hash.startswith("$argon2")


def test_login_is_refused_without_a_jwt_secret(client, users, monkeypatch):
    monkeypatch.setattr(app.state.settings, "jwt_secret", None)

    response = client.post("/auth/login", json={"email": "clerk@example.com", "password": PASSWORD})

    assert response.status_code == 503


def _token(claims: dict, secret: str | None = None) -> dict[str, str]:
    token = jwt.encode(claims, secret or app.state.settings.jwt_secret, algorithm="HS256")
    return {"Authorization": f"Bearer {token}"}


def test_expired_forged_or_garbage_tokens_are_401(client, users):
    user = users["reviewer"]
    claims = {"sub": str(user.id), "email": user.email, "role": "admin", "tenant_id": 1}
    past = datetime.now(UTC) - timedelta(minutes=1)
    future = datetime.now(UTC) + timedelta(hours=1)

    for headers in (
        _token({**claims, "exp": past}),
        _token({**claims, "exp": future}, secret="someone-elses-secret-of-32-bytes!!"),
        _token(claims),  # no expiry
        {"Authorization": "Bearer not-a-token"},
    ):
        assert client.get("/me", headers=headers).status_code == 401


def _call(client: TestClient, method: str, path: str, headers: dict | None = None) -> int:
    return client.request(method, path, headers=headers or {}).status_code


def test_every_route_is_listed():
    routes = {
        (method, route.path.replace("{invoice_id}", "1"))
        for route in app.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    }
    assert routes == PUBLIC | API_KEY | REVIEWER | ADMIN


@pytest.mark.parametrize("method,path", sorted(REVIEWER | ADMIN | API_KEY))
def test_no_route_is_reachable_without_credentials(client, method, path):
    assert _call(client, method, path) == 401


@pytest.mark.parametrize("method,path", sorted(ADMIN))
def test_reviewers_cannot_reach_admin_routes(client, users, method, path):
    assert _call(client, method, path, auth_header(users["reviewer"])) == 403


def test_a_login_token_is_not_an_api_key(client, users):
    assert _call(client, "POST", "/ingest/email", auth_header(users["admin"])) == 401


def test_admins_can_do_what_reviewers_do(client, users):
    assert client.get("/invoices", headers=auth_header(users["admin"])).status_code == 200


def test_api_key_is_shown_once_stored_hashed_and_files_email_under_its_tenant(
    engine, client, users
):
    response = client.post(
        "/admin/api-keys", json={"name": "n8n"}, headers=auth_header(users["admin"])
    )

    assert response.status_code == 201
    key = response.json()["key"]
    with Session(engine) as session:
        stored = session.scalars(select(ApiKey)).one()
    assert stored.key_hash != key and key not in stored.key_hash
    emailed = client.post(
        "/ingest/email",
        files={"file": ("invoice.pdf", make_pdf("Invoice INV-0009 " * 10), "application/pdf")},
        data={"sender": "billing@supplier.example"},
        headers={"X-API-Key": key},
    )
    assert emailed.status_code == 202
    with Session(engine) as session:
        invoice = session.get(Invoice, emailed.json()["invoice_id"])
        assert invoice.tenant_id == users["admin"].tenant_id


def _csv_rows(response) -> list[list[str]]:
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


def test_another_tenant_cannot_see_or_decide_an_invoice(engine, client, users, tmp_path):
    with Session(engine) as session, session.begin():
        tenant_a = session.get(Tenant, users["reviewer"].tenant_id)
        invoice_id = make_invoice(session, tenant_a, "hash-a", status="exception").id
        approved = make_invoice(session, tenant_a, "hash-b", status="approved")
        write_audit(session, "system", "decided", approved, None, {"action": "approve"})
    (tmp_path / "hash-a").write_bytes(make_pdf("Invoice INV-A " * 10))
    owner = auth_header(users["reviewer"])
    other = auth_header(users["other_tenant"])
    assert client.get(f"/invoices/{invoice_id}", headers=owner).status_code == 200

    for path in (
        f"/invoices/{invoice_id}",
        f"/invoices/{invoice_id}/document",
        f"/invoices/{invoice_id}/audit",
    ):
        assert client.get(path, headers=other).status_code == 404
    approve = client.post(f"/invoices/{invoice_id}/approve", json={"version": 1}, headers=other)
    reject = client.post(
        f"/invoices/{invoice_id}/reject", json={"version": 1, "reason": "x"}, headers=other
    )
    assert (approve.status_code, reject.status_code) == (404, 404)
    assert client.get("/invoices", headers=other).json()["items"] == []
    assert client.get("/invoices/counts", headers=other).json() == {}
    today = datetime.now(MANILA).date()
    for name in ("approved", "audit"):
        params = {"from": today, "to": today}
        assert len(_csv_rows(client.get(f"/exports/{name}.csv", params=params, headers=owner))) == 2
        # Header only.
        assert len(_csv_rows(client.get(f"/exports/{name}.csv", params=params, headers=other))) == 1
    with Session(engine) as session:
        assert session.get(Invoice, invoice_id).status == "exception"


def test_the_same_pdf_in_two_tenants_is_two_invoices(engine, client, users):
    pdf = make_pdf("Invoice INV-0010 " * 10)
    files = {"file": ("invoice.pdf", pdf, "application/pdf")}

    mine = client.post("/invoices/upload", files=files, headers=auth_header(users["reviewer"]))
    theirs = client.post(
        "/invoices/upload", files=files, headers=auth_header(users["other_tenant"])
    )

    assert (mine.status_code, theirs.status_code) == (202, 202)
    assert mine.json() != theirs.json()
