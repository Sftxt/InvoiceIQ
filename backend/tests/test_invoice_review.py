from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import create_database_engine
from app.core.database import get_db
from app.main import app
from app.api.routes.auth import get_current_user
from app.models import Base, Document, Invoice, InvoiceExtractionMetadata, InvoiceLineItem, User


def make_client(tmp_path):
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'review.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with Session(engine) as session:
        user = User(email="reviewer@example.com", password_hash="unused", role="reviewer", is_active=True)
        session.add(user)
        session.commit()
        session.refresh(user)
        user_id = user.id

    app.dependency_overrides[get_current_user] = lambda: User(id=user_id, email="reviewer@example.com", password_hash="unused", role="reviewer", is_active=True)
    return TestClient(app), engine


def invoice_payload():
    return {
        "data": {
            "invoice_number": "INV-REVIEW-1",
            "invoice_date": "2026-11-28",
            "due_date": "2026-12-28",
            "supplier_name": "Northstar",
            "supplier_address": "10 Market Street",
            "supplier_email": "billing@northstar.example",
            "customer_name": "Example Customer",
            "customer_address": "20 High Street",
            "subtotal": "90.00",
            "tax": "10.00",
            "discount": "0.00",
            "total": "100.00",
            "currency": "USD",
            "payment_terms": "Net 30",
            "line_items": [{
                "description": "Consulting",
                "quantity": "1",
                "unit_price": "90.00",
                "tax_rate": "10.00",
                "amount": "90.00",
            }],
        },
        "corrected_fields": ["invoice_number", "line_items.0.description"],
    }


def test_list_filter_detail_patch_and_approve(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    try:
        with Session(engine) as session:
            invoice = Invoice(
                id="review-invoice-1",
                invoice_number="INV-OLD",
                status="needs_review",
                currency="USD",
                source="upload",
                user_id=client.app.dependency_overrides[get_current_user]().id,
                extraction_metadata=InvoiceExtractionMetadata(
                    confidence={"invoice_number": 0.5},
                    validation={"raw_text": "Invoice text", "has_text": True},
                    corrected_fields=[],
                ),
                line_items=[InvoiceLineItem(description="Old line", quantity=1, amount=50)],
            )
            session.add(invoice)
            session.commit()

        listed = client.get("/api/invoices", params={"status": "needs_review", "page": 1, "page_size": 20})
        assert listed.status_code == 200
        assert listed.json()["total"] == 1
        assert listed.json()["items"][0]["id"] == "review-invoice-1"

        detail = client.get("/api/invoices/review-invoice-1")
        assert detail.status_code == 200
        assert detail.json()["data"]["invoice_number"] == "INV-OLD"

        patched = client.patch("/api/invoices/review-invoice-1", json=invoice_payload())
        assert patched.status_code == 200
        assert patched.json()["data"]["invoice_number"] == "INV-REVIEW-1"
        assert patched.json()["data"]["line_items"][0]["description"] == "Consulting"
        assert patched.json()["metadata"]["corrected_fields"] == ["invoice_number", "line_items.0.description"]

        approved = client.post("/api/invoices/review-invoice-1/approve")
        assert approved.status_code == 200
        assert approved.json()["status"] == "completed"
        assert approved.json()["approved"] is True
        assert approved.json()["approved_at"] is not None

        audit = client.get("/api/invoices/review-invoice-1/audit")
        assert audit.status_code == 200
        event_types = {event["event_type"] for event in audit.json()}
        assert "corrected" in event_types
        assert "approved" in event_types

        second_approval = client.post("/api/invoices/review-invoice-1/approve")
        assert second_approval.status_code == 409

        edit_approved = client.patch("/api/invoices/review-invoice-1", json=invoice_payload())
        assert edit_approved.status_code == 409

        reprocessed = client.post("/api/invoices/review-invoice-1/process")
        assert reprocessed.status_code == 409
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_invalid_status_and_corrected_field_are_rejected(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    try:
        listed = client.get("/api/invoices", params={"status": "unknown"})
        assert listed.status_code == 422

        with Session(engine) as session:
            session.add(Invoice(id="invalid-fields", status="needs_review", currency="USD", source="upload", user_id=client.app.dependency_overrides[get_current_user]().id))
            session.commit()

        payload = invoice_payload()
        payload["corrected_fields"] = ["unknown_field"]
        response = client.patch("/api/invoices/invalid-fields", json=payload)
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_approval_rejects_missing_core_fields(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    try:
        with Session(engine) as session:
            session.add(Invoice(id="incomplete", status="needs_review", source="upload", user_id=client.app.dependency_overrides[get_current_user]().id))
            session.commit()

        response = client.post("/api/invoices/incomplete/approve")
        assert response.status_code == 422
        assert "Missing required approval fields" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_missing_invoice_and_document_are_safe(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    try:
        assert client.get("/api/invoices/missing").status_code == 404
        assert client.patch("/api/invoices/missing", json=invoice_payload()).status_code == 404
        assert client.post("/api/invoices/missing/approve").status_code == 404
        assert client.get("/api/invoices/missing/document").status_code == 404
        assert client.get("/api/invoices/missing/audit").status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_document_endpoint_serves_uploaded_file(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    document_path = tmp_path / "invoice.pdf"
    document_path.write_bytes(b"%PDF-1.7 test")

    try:
        with Session(engine) as session:
            document = Document(
                id="document-1",
                original_filename="invoice.pdf",
                content_type="application/pdf",
                size_bytes=document_path.stat().st_size,
                storage_path=str(document_path),
                status="needs_review",
            )
            invoice = Invoice(
                id="document-invoice",
                status="needs_review",
                source="upload",
                document_id=document.id,
                user_id=client.app.dependency_overrides[get_current_user]().id,
            )
            session.add(document)
            session.add(invoice)
            session.commit()

        response = client.get("/api/invoices/document-invoice/document")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/pdf")
        assert response.content == b"%PDF-1.7 test"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_image_preview_and_owned_document_download(tmp_path) -> None:
    from PIL import Image
    from io import BytesIO

    client, engine = make_client(tmp_path)
    image_output = BytesIO()
    Image.new("RGB", (20, 20), "white").save(image_output, format="PNG")

    try:
        with Session(engine) as session:
            document = Document(
                id="image-document",
                original_filename="invoice.png",
                content_type="image/png",
                size_bytes=len(image_output.getvalue()),
                storage_path=str(tmp_path / "invoice.png"),
                status="needs_review",
            )
            invoice = Invoice(
                id="image-invoice",
                status="needs_review",
                source="upload",
                document_id=document.id,
                user_id=client.app.dependency_overrides[get_current_user]().id,
            )
            session.add(document)
            session.add(invoice)
            session.commit()

        (tmp_path / "invoice.png").write_bytes(image_output.getvalue())

        preview = client.get("/api/invoices/image-invoice/document/preview")
        assert preview.status_code == 200
        assert preview.headers["content-type"] == "image/png"
        assert preview.content == image_output.getvalue()

        download = client.get("/api/invoices/image-invoice/document")
        assert download.status_code == 200
        assert download.content == image_output.getvalue()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_document_download_rejects_another_users_invoice(tmp_path) -> None:
    client, engine = make_client(tmp_path)
    try:
        with Session(engine) as session:
            other_user = User(
                email="other@example.com",
                password_hash="unused",
                role="reviewer",
                is_active=True,
            )
            session.add(other_user)
            session.flush()
            document = Document(
                id="private-document",
                original_filename="private.pdf",
                content_type="application/pdf",
                size_bytes=4,
                storage_path="/not/exposed/private.pdf",
                status="needs_review",
            )
            invoice = Invoice(
                id="private-invoice",
                status="needs_review",
                source="upload",
                document_id=document.id,
                user_id=other_user.id,
            )
            session.add(document)
            session.add(invoice)
            session.commit()

        assert client.get("/api/invoices/private-invoice/document").status_code == 404
        assert client.get("/api/invoices/private-invoice/document/preview").status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
