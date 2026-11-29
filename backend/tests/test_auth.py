from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import create_database_engine, get_db
from app.main import app
from app.models import Base, Invoice, User


def make_auth_client(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-phase9-secret-32-bytes-long-safe")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    from app.core.config import get_settings

    get_settings.cache_clear()
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'auth.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    return TestClient(app), engine


def test_register_login_and_me(monkeypatch, tmp_path) -> None:
    client, engine = make_auth_client(tmp_path, monkeypatch)
    try:
        registered = client.post("/api/auth/register", json={"email": "reviewer@example.com", "password": "long-secure-password"})
        assert registered.status_code == 201
        body = registered.json()
        assert body["user"]["email"] == "reviewer@example.com"
        assert "password_hash" not in body["user"]

        login = client.post("/api/auth/login", json={"email": "reviewer@example.com", "password": "long-secure-password"})
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "reviewer@example.com"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_invalid_credentials_and_unauthorized_requests(monkeypatch, tmp_path) -> None:
    client, engine = make_auth_client(tmp_path, monkeypatch)
    try:
        registered = client.post("/api/auth/register", json={"email": "user@example.com", "password": "long-secure-password"})
        assert registered.status_code == 201

        login = client.post("/api/auth/login", json={"email": "user@example.com", "password": "wrong-password"})
        assert login.status_code == 401

        unauthorized = client.get("/api/invoices")
        assert unauthorized.status_code == 401

        malformed = client.get("/api/invoices", headers={"Authorization": "Bearer not-a-token"})
        assert malformed.status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_expired_token(monkeypatch, tmp_path) -> None:
    client, engine = make_auth_client(tmp_path, monkeypatch)
    try:
        with Session(engine) as session:
            user = User(email="expired@example.com", password_hash="unused", role="reviewer", is_active=True)
            session.add(user)
            session.commit()
            session.refresh(user)

            expired = jwt.encode(
                {
                    "sub": user.id,
                    "role": "reviewer",
                    "iat": datetime.now(timezone.utc) - timedelta(minutes=31),
                    "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
                    "type": "access",
                },
                "test-phase9-secret-32-bytes-long-safe",
                algorithm="HS256",
            )

        response = client.get("/api/invoices", headers={"Authorization": f"Bearer {expired}"})
        assert response.status_code == 401
        assert "expired" in response.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_role_based_admin_access(monkeypatch, tmp_path) -> None:
    client, engine = make_auth_client(tmp_path, monkeypatch)
    try:
        reviewer = client.post("/api/auth/register", json={"email": "reviewer@example.com", "password": "long-secure-password"}).json()
        reviewer_token = reviewer["access_token"]

        forbidden = client.get("/api/auth/admin/users", headers={"Authorization": f"Bearer {reviewer_token}"})
        assert forbidden.status_code == 403

        with Session(engine) as session:
            admin = session.query(User).filter(User.email == "reviewer@example.com").first()
            admin.role = "admin"
            session.commit()

        admin_login = client.post("/api/auth/login", json={"email": "reviewer@example.com", "password": "long-secure-password"}).json()
        allowed = client.get("/api/auth/admin/users", headers={"Authorization": f"Bearer {admin_login['access_token']}"})
        assert allowed.status_code == 200
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_cross_user_invoice_access(monkeypatch, tmp_path) -> None:
    client, engine = make_auth_client(tmp_path, monkeypatch)
    try:
        with Session(engine) as session:
            owner = User(email="owner@example.com", password_hash="unused", role="reviewer", is_active=True)
            other = User(email="other@example.com", password_hash="unused", role="reviewer", is_active=True)
            session.add_all([owner, other])
            session.flush()
            invoice = Invoice(id="owned-invoice", status="needs_review", source="upload", user_id=owner.id)
            session.add(invoice)
            session.commit()

            owner_token = jwt.encode({"sub": owner.id, "role": "reviewer", "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=30), "type": "access"}, "test-phase9-secret-32-bytes-long-safe", algorithm="HS256")
            other_token = jwt.encode({"sub": other.id, "role": "reviewer", "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=30), "type": "access"}, "test-phase9-secret-32-bytes-long-safe", algorithm="HS256")

        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        other_headers = {"Authorization": f"Bearer {other_token}"}

        assert client.get("/api/invoices/owned-invoice", headers=owner_headers).status_code == 200
        assert client.get("/api/invoices/owned-invoice", headers=other_headers).status_code == 404
        assert client.get("/api/invoices/owned-invoice/document", headers=other_headers).status_code == 404
        assert client.patch("/api/invoices/owned-invoice", headers=other_headers, json={"data": {"invoice_number": "HACK"}, "corrected_fields": ["invoice_number"]}).status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
