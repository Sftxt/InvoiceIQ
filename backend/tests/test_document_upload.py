from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import create_database_engine
from app.main import app
from app.models import Base, Document, Invoice, User
from app.core.database import get_db
from app.api.routes import invoices as invoice_routes
from app.api.routes.auth import get_current_user


class UploadTestSettings:
    max_upload_size_bytes = 1024 * 1024
    max_upload_size_mb = 1

    def __init__(self, upload_directory: Path) -> None:
        self.upload_directory = upload_directory


def test_pdf_upload_creates_document_and_invoice(tmp_path: Path, monkeypatch) -> None:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: UploadTestSettings(tmp_path))
    app.dependency_overrides[get_current_user] = lambda: User(id="upload-user", email="upload@example.com", password_hash="unused", role="reviewer", is_active=True)

    def fake_extract(_path):
        from app.services.invoice_extraction import ExtractedInvoice

        return ExtractedInvoice(
            invoice_number="INV-100",
            line_items=[{
                "description": "Consulting",
                "quantity": 2,
                "unit_price": 50,
                "amount": 100,
            }],
            raw_text="Invoice Number: INV-100",
            confidence={"invoice_number": 0.85},
        )

    monkeypatch.setattr(invoice_routes, "extract_invoice_with_llm", lambda _path, _provider: fake_extract(_path))
    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        import pymupdf

        pdf = pymupdf.open()
        page = pdf.new_page()
        page.insert_text((72, 72), "Invoice Number: INV-100")
        pdf_bytes = pdf.tobytes()
        pdf.close()

        response = client.post(
            "/api/invoices/upload",
            files={"file": ("invoice.pdf", pdf_bytes, "application/pdf")},
        )

        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "needs_review"
        assert body["filename"] == "invoice.pdf"

        with Session(engine) as session:
            document = session.get(Document, body["document_id"])
            invoice = session.get(Invoice, body["document_id"])
            assert document is not None
            assert invoice is not None
            assert document.original_filename == "invoice.pdf"
            assert document.status == "needs_review"
            assert invoice.invoice_number == "INV-100"
            assert invoice.status == "needs_review"
            assert invoice.extraction_metadata is not None
            assert invoice.extraction_metadata.validation["raw_text"] == "Invoice Number: INV-100"
            assert len(invoice.line_items) == 1
            assert Path(document.storage_path).exists()

        result = client.get(f"/api/invoices/{body['document_id']}")
        assert result.status_code == 200
        assert result.json()["data"]["invoice_number"] == "INV-100"
        assert result.json()["data"]["line_items"][0]["description"] == "Consulting"

        processed = client.post(f"/api/invoices/{body['document_id']}/process")
        assert processed.status_code == 200
        assert processed.json()["status"] == "needs_review"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_rejects_unsupported_file_type(tmp_path: Path, monkeypatch) -> None:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: UploadTestSettings(tmp_path))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: User(id="upload-user", email="upload@example.com", password_hash="unused", role="reviewer", is_active=True)

    try:
        response = TestClient(app).post(
            "/api/invoices/upload",
            files={"file": ("invoice.txt", b"not a document", "text/plain")},
        )
        assert response.status_code == 400
        assert "Only PDF, PNG, JPG, JPEG, TIFF, XLSX, XLS, and CSV" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_rejects_empty_document(tmp_path: Path, monkeypatch) -> None:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: UploadTestSettings(tmp_path))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: User(id="upload-user", email="upload@example.com", password_hash="unused", role="reviewer", is_active=True)

    try:
        response = TestClient(app).post(
            "/api/invoices/upload",
            files={"file": ("invoice.pdf", b"", "application/pdf")},
        )
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_rejects_corrupted_pdf(tmp_path: Path, monkeypatch) -> None:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: UploadTestSettings(tmp_path))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: User(id="upload-user", email="upload@example.com", password_hash="unused", role="reviewer", is_active=True)

    try:
        response = TestClient(app).post(
            "/api/invoices/upload",
            files={"file": ("broken.pdf", b"%PDF-broken", "application/pdf")},
        )
        assert response.status_code == 400
        assert "corrupted" in response.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_rejects_mismatched_file_contents(tmp_path: Path, monkeypatch) -> None:
    engine = create_database_engine(f"sqlite+pysqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)

    def override_db():
        with Session(engine) as session:
            yield session

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: UploadTestSettings(tmp_path))
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: User(id="upload-user", email="upload@example.com", password_hash="unused", role="reviewer", is_active=True)

    try:
        response = TestClient(app).post(
            "/api/invoices/upload",
            files={"file": ("fake.png", b"not an image", "image/png")},
        )
        assert response.status_code == 400
        assert "do not match" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_rejects_oversized_upload_before_storage(tmp_path: Path, monkeypatch) -> None:
    class OversizedSettings:
        max_upload_size_bytes = 10
        upload_directory = tmp_path
        app_env = "development"

    monkeypatch.setattr(invoice_routes, "get_settings", lambda: OversizedSettings())
    app.dependency_overrides[get_current_user] = lambda: User(
        id="upload-user",
        email="upload@example.com",
        password_hash="unused",
        role="reviewer",
        is_active=True,
    )

    try:
        response = TestClient(app).post(
            "/api/invoices/upload",
            files={"file": ("invoice.pdf", b"%PDF-" + b"x" * 20, "application/pdf")},
        )
        assert response.status_code == 413
    finally:
        app.dependency_overrides.clear()


def test_database_commit_failure_deletes_uploaded_object(tmp_path: Path, monkeypatch) -> None:
    deleted = []

    class FakeStorage:
        def upload(self, content: bytes, suffix: str, content_type: str) -> tuple[str, str]:
            del content_type
            return f"supabase://invoice-documents/test-object{suffix}", "test-object"

        def delete(self, reference: str) -> None:
            deleted.append(reference)

        def download(self, reference: str) -> bytes:
            del reference
            return b"%PDF-1.7"

    class FakeDB:
        def add(self, value) -> None:
            del value

        def commit(self) -> None:
            raise RuntimeError("database commit failed")

        def refresh(self, value) -> None:
            del value

        def rollback(self) -> None:
            return None

    import pymupdf

    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Invoice")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    def override_db():
        yield FakeDB()

    monkeypatch.setattr(invoice_routes, "get_document_storage", lambda settings: FakeStorage())
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: User(
        id="upload-user",
        email="upload@example.com",
        password_hash="unused",
        role="reviewer",
        is_active=True,
    )

    try:
        response = TestClient(app, raise_server_exceptions=False).post(
            "/api/invoices/upload",
            files={"file": ("invoice.pdf", pdf_bytes, "application/pdf")},
        )
        assert response.status_code == 500
        assert deleted == ["supabase://invoice-documents/test-object.pdf"]
    finally:
        app.dependency_overrides.clear()
