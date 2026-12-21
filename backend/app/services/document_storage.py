from pathlib import Path
from uuid import uuid4
from contextlib import contextmanager
from tempfile import NamedTemporaryFile
from typing import Iterator, Protocol

import httpx


class DocumentStorageError(RuntimeError):
    pass


class DocumentStorage(Protocol):
    def upload(self, content: bytes, suffix: str, content_type: str) -> tuple[str, str]:
        ...

    def download(self, reference: str) -> bytes:
        ...

    def delete(self, reference: str) -> None:
        ...


class LocalDocumentStorage:
    def __init__(self, upload_directory: Path) -> None:
        self.upload_directory = upload_directory

    def upload(self, content: bytes, suffix: str, content_type: str) -> tuple[str, str]:
        del content_type
        storage_path, document_id = safe_storage_path(self.upload_directory, suffix)
        storage_path.write_bytes(content)
        return str(storage_path), document_id

    def download(self, reference: str) -> bytes:
        path = Path(reference)
        if not path.is_file():
            raise DocumentStorageError("Stored document file not found")
        return path.read_bytes()

    def delete(self, reference: str) -> None:
        Path(reference).unlink(missing_ok=True)


class SupabaseDocumentStorage:
    def __init__(self, url: str, service_role_key: str, bucket: str) -> None:
        self.url = url.rstrip("/")
        self.service_role_key = service_role_key
        self.bucket = bucket

    def upload(self, content: bytes, suffix: str, content_type: str) -> tuple[str, str]:
        document_id = str(uuid4())
        object_key = f"{document_id}{suffix}"
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
            "Content-Type": content_type,
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(
                    f"{self.url}/storage/v1/object/{self.bucket}/{object_key}",
                    headers=headers,
                    content=content,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise DocumentStorageError("Supabase document upload failed") from exc
        return f"supabase://{self.bucket}/{object_key}", document_id

    def download(self, reference: str) -> bytes:
        object_key = parse_supabase_reference(reference, self.bucket)
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(
                    f"{self.url}/storage/v1/object/{self.bucket}/{object_key}",
                    headers=headers,
                )
                response.raise_for_status()
                return response.content
        except httpx.HTTPError as exc:
            raise DocumentStorageError("Supabase document download failed") from exc

    def delete(self, reference: str) -> None:
        object_key = parse_supabase_reference(reference, self.bucket)
        headers = {
            "Authorization": f"Bearer {self.service_role_key}",
            "apikey": self.service_role_key,
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.delete(
                    f"{self.url}/storage/v1/object/{self.bucket}",
                    headers=headers,
                    json={"prefixes": [object_key]},
                )
                response.raise_for_status()
        except httpx.HTTPError:
            pass


class HybridDocumentStorage:
    def __init__(
        self,
        local: LocalDocumentStorage,
        cloud: SupabaseDocumentStorage | None,
        app_env: str,
    ) -> None:
        self.local = local
        self.cloud = cloud
        self.app_env = app_env

    def upload(self, content: bytes, suffix: str, content_type: str) -> tuple[str, str]:
        if self.app_env == "production":
            if self.cloud is None:
                raise DocumentStorageError("Supabase storage is not configured")
            return self.cloud.upload(content, suffix, content_type)
        return self.local.upload(content, suffix, content_type)

    def download(self, reference: str) -> bytes:
        if reference.startswith("supabase://"):
            if self.cloud is None:
                raise DocumentStorageError("Supabase storage is not configured")
            return self.cloud.download(reference)
        return self.local.download(reference)

    def delete(self, reference: str) -> None:
        if reference.startswith("supabase://"):
            if self.cloud is not None:
                self.cloud.delete(reference)
            return
        self.local.delete(reference)


def parse_supabase_reference(reference: str, expected_bucket: str) -> str:
    prefix = "supabase://"
    if not reference.startswith(prefix):
        raise DocumentStorageError("Invalid Supabase document reference")
    remainder = reference[len(prefix):]
    bucket, separator, object_key = remainder.partition("/")
    if not separator or bucket != expected_bucket or not object_key:
        raise DocumentStorageError("Invalid Supabase document reference")
    return object_key


def get_document_storage(settings) -> DocumentStorage:
    app_env = getattr(settings, "app_env", "development")
    supabase_url = getattr(settings, "supabase_url", "")
    supabase_key = getattr(settings, "supabase_service_role_key", "")
    bucket = getattr(settings, "supabase_storage_bucket", "invoice-documents")
    normalized_app_env = str(app_env).lower()
    upload_directory = getattr(settings, "upload_directory", Path("uploads"))
    local = LocalDocumentStorage(Path(upload_directory))
    cloud = None
    if supabase_url and supabase_key:
        cloud = SupabaseDocumentStorage(supabase_url, supabase_key, bucket)
    if normalized_app_env == "production" and cloud is None:
        raise DocumentStorageError("Supabase storage is not configured")
    return HybridDocumentStorage(local, cloud, normalized_app_env)


@contextmanager
def temporary_document(storage: DocumentStorage, reference: str, suffix: str) -> Iterator[Path]:
    content = storage.download(reference)
    temporary = NamedTemporaryFile(prefix="invoiceiq-", suffix=suffix, delete=False)
    try:
        with temporary:
            temporary.write(content)
        yield Path(temporary.name)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel",
    ".csv": "text/csv",
}


def validate_filename(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_TYPES:
        raise ValueError("Only PDF, PNG, JPG, JPEG, TIFF, XLSX, XLS, and CSV files are supported")
    return suffix


def validate_content(content_type: str, suffix: str, content: bytes) -> str:
    if not content:
        raise ValueError("Uploaded document is empty")

    expected = ALLOWED_TYPES[suffix]
    declared = (content_type or "").split(";", 1)[0].lower()
    if declared not in {expected, "application/octet-stream"}:
        raise ValueError("File content type does not match the selected document type")

    signatures = {
        ".pdf": content.startswith(b"%PDF"),
        ".png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        ".jpg": content.startswith(b"\xff\xd8\xff"),
        ".jpeg": content.startswith(b"\xff\xd8\xff"),
        ".tif": content.startswith((b"II*\x00", b"MM\x00*")),
        ".tiff": content.startswith((b"II*\x00", b"MM\x00*")),
        ".xlsx": content.startswith(b"PK\x03\x04"),
        ".xls": content.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"),
        ".csv": True,
    }
    if not signatures[suffix]:
        raise ValueError("File contents do not match the selected document format")

    if suffix == ".pdf":
        try:
            import pymupdf

            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                if pdf.page_count < 1:
                    raise ValueError("Uploaded PDF has no pages")
        except Exception as exc:
            raise ValueError("Uploaded PDF is corrupted") from exc

    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        try:
            from io import BytesIO

            from PIL import Image

            with Image.open(BytesIO(content)) as image:
                image.verify()
        except Exception as exc:
            raise ValueError("Uploaded image is corrupted") from exc

    if suffix == ".xlsx":
        try:
            from io import BytesIO

            import openpyxl

            workbook = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
            if not workbook.sheetnames:
                raise ValueError("Workbook has no worksheets")
            workbook.close()
        except Exception as exc:
            raise ValueError("Uploaded XLSX workbook is corrupted") from exc

    if suffix == ".xls":
        try:
            import xlrd

            workbook = xlrd.open_workbook(file_contents=content)
            if workbook.sheet_names() == []:
                raise ValueError("Workbook has no worksheets")
        except Exception as exc:
            raise ValueError("Uploaded XLS workbook is corrupted") from exc

    if suffix == ".csv":
        try:
            _decode_csv_content(content)
        except UnicodeDecodeError as exc:
            raise ValueError("Uploaded CSV uses an unsupported text encoding") from exc

    return expected


def _decode_csv_content(content: bytes) -> str:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return content.decode("utf-16")
        except UnicodeDecodeError:
            pass

    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = content.decode(encoding)
            if "\x00" not in text:
                return text
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("csv", content, 0, max(1, len(content)), "unsupported encoding")


def safe_storage_path(upload_directory: Path, suffix: str) -> tuple[Path, str]:
    upload_directory.mkdir(parents=True, exist_ok=True)
    document_id = str(uuid4())
    storage_path = upload_directory / f"{document_id}{suffix}"
    return storage_path, document_id
