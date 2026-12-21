from pathlib import Path

from app.services.document_storage import (
    LocalDocumentStorage,
    SupabaseDocumentStorage,
    parse_supabase_reference,
    temporary_document,
)


def test_local_storage_upload_download_delete(tmp_path: Path) -> None:
    storage = LocalDocumentStorage(tmp_path)
    reference, document_id = storage.upload(b"%PDF-1.7", ".pdf", "application/pdf")

    assert document_id
    assert storage.download(reference) == b"%PDF-1.7"

    storage.delete(reference)
    assert not Path(reference).exists()


def test_temporary_document_is_removed(tmp_path: Path) -> None:
    storage = LocalDocumentStorage(tmp_path)
    reference, _ = storage.upload(b"%PDF-1.7", ".pdf", "application/pdf")

    with temporary_document(storage, reference, ".pdf") as path:
        temporary_path = path
        assert path.read_bytes() == b"%PDF-1.7"

    assert not temporary_path.exists()


def test_supabase_storage_uses_private_bucket_api(monkeypatch) -> None:
    calls = {}

    class Response:
        content = b"%PDF-1.7"

        def raise_for_status(self) -> None:
            return None

    class Client:
        def __init__(self, **kwargs) -> None:
            calls["timeout"] = kwargs["timeout"]

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> None:
            return None

        def post(self, url, **kwargs):
            calls["post_url"] = url
            calls["post_headers"] = kwargs["headers"]
            calls["post_content"] = kwargs["content"]
            return Response()

        def get(self, url, **kwargs):
            calls["get_url"] = url
            calls["get_headers"] = kwargs["headers"]
            return Response()

        def delete(self, url, **kwargs):
            calls["delete_url"] = url
            calls["delete_body"] = kwargs["json"]
            return Response()

    monkeypatch.setattr("app.services.document_storage.httpx.Client", Client)
    storage = SupabaseDocumentStorage(
        "https://project.supabase.co",
        "service-role-test-value",
        "invoice-documents",
    )

    reference, document_id = storage.upload(b"%PDF-1.7", ".pdf", "application/pdf")
    assert document_id
    assert reference.startswith("supabase://invoice-documents/")
    assert storage.download(reference) == b"%PDF-1.7"

    storage.delete(reference)
    object_key = parse_supabase_reference(reference, "invoice-documents")
    assert object_key == f"{document_id}.pdf"
    assert calls["post_headers"]["apikey"] == "service-role-test-value"
    assert calls["get_headers"]["Authorization"] == "Bearer service-role-test-value"
    assert calls["delete_body"]["prefixes"] == [object_key]
