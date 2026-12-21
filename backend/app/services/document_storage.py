from pathlib import Path
from uuid import uuid4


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
