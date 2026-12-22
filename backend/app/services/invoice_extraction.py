import csv
import logging
import re
from dataclasses import dataclass, field
from io import BytesIO, StringIO
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.schemas.invoice import InvoiceDataSchema

logger = logging.getLogger(__name__)


@dataclass
class ExtractedInvoice:
    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    supplier_name: str | None = None
    supplier_address: str | None = None
    supplier_email: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    discount: Decimal | None = None
    total: Decimal | None = None
    currency: str | None = None
    payment_terms: str | None = None
    line_items: list[dict] = field(default_factory=list)
    raw_text: str = ""
    confidence: dict[str, float] = field(default_factory=dict)
    llm_used: bool = False
    llm_provider: str | None = None
    llm_error: str | None = None


def _decode_csv_bytes(content: bytes) -> str:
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
    return content.decode("latin-1", errors="replace")


def _tabular_text(rows: list[list[object]], sheet_name: str | None = None) -> str:
    lines: list[str] = []
    if sheet_name:
        lines.append(f"Sheet: {sheet_name}")
    for row in rows:
        values = ["" if value is None else str(value).strip() for value in row]
        values = [value for value in values if value]
        if not values:
            continue
        if len(values) == 2:
            lines.append(f"{values[0]}: {values[1]}")
        else:
            lines.append(" ".join(values))
    return "\n".join(lines)


def _extract_spreadsheet_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        import openpyxl

        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            sheets = []
            for worksheet in workbook.worksheets:
                rows = [[cell.value for cell in row] for row in worksheet.iter_rows()]
                sheets.append(_tabular_text(rows, worksheet.title))
            return "\n".join(part for part in sheets if part).strip()
        finally:
            workbook.close()

    if suffix == ".xls":
        import xlrd

        workbook = xlrd.open_workbook(str(path))
        sheets = []
        for sheet in workbook.sheets():
            rows = [[sheet.cell_value(row_index, column_index) for column_index in range(sheet.ncols)]
                    for row_index in range(sheet.nrows)]
            sheets.append(_tabular_text(rows, sheet.name))
        return "\n".join(part for part in sheets if part).strip()

    text = _decode_csv_bytes(path.read_bytes())
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = [[value.strip() for value in row] for row in csv.reader(StringIO(text), dialect=dialect)]
    return _tabular_text(rows)


def _extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xls", ".csv"}:
        try:
            return _extract_spreadsheet_text(path)
        except (ImportError, OSError, RuntimeError, ValueError):
            return ""
    if suffix == ".pdf":
        try:
            import pymupdf

            with pymupdf.open(path) as document:
                text = "\n".join(page.get_text("text") for page in document)
            if text.strip():
                return text.strip()
        except ImportError:
            pass

    try:
        from PIL import Image
        import pytesseract

        if suffix == ".pdf":
            import pymupdf

            with pymupdf.open(path) as document:
                images = [page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("png") for page in document]
            text_parts = []
            for image_bytes in images:
                text_parts.append(pytesseract.image_to_string(Image.open(BytesIO(image_bytes))))
            return "\n".join(text_parts).strip()

        if suffix in {".tif", ".tiff"}:
            with Image.open(path) as image:
                text_parts = []
                for frame_index in range(getattr(image, "n_frames", 1)):
                    image.seek(frame_index)
                    text_parts.append(pytesseract.image_to_string(image.copy()))
            return "\n".join(text_parts).strip()

        return pytesseract.image_to_string(Image.open(path)).strip()
    except (ImportError, OSError, RuntimeError):
        return ""


def _label_value(text: str, labels: tuple[str, ...]) -> str | None:
    pattern = r"(?im)^\s*(?:" + "|".join(re.escape(label) for label in labels) + r")\s*[:#-]?\s*(.+?)\s*$"
    match = re.search(pattern, text)
    return match.group(1).strip() if match else None


def _parse_decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    cleaned = re.sub(r"[^0-9.,-]", "", value)
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        cleaned = cleaned.replace(",", "") if len(parts[-1]) > 2 else cleaned.replace(",", ".")
    if cleaned.count(".") > 1:
        cleaned = cleaned.replace(".", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for pattern in (r"(\d{4}-\d{1,2}-\d{1,2})", r"(\d{1,2}/\d{1,2}/\d{4})", r"(\d{1,2}-\d{1,2}-\d{4})"):
        match = re.search(pattern, value)
        if not match:
            continue
        candidate = match.group(1)
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%m-%d-%Y"):
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                pass
    return None


def _parse_line_items(text: str) -> list[dict]:
    items: list[dict] = []
    pattern = re.compile(
        r"(?m)^\s*(.+?)\s+(\d+(?:\.\d+)?)\s+(?:[$€£¥]?\s*)([\d][\d,]*(?:\.\d+)?)\s+(?:[$€£¥]?\s*)([\d][\d,]*(?:\.\d+)?)\s*$"
    )
    excluded = {"subtotal", "tax", "total", "total due", "amount due", "grand total"}
    for match in pattern.finditer(text):
        description, quantity, unit_price, amount = match.groups()
        if description.lower().strip() in excluded:
            continue
        items.append({
            "description": description.strip(),
            "quantity": _parse_decimal(quantity),
            "unit_price": _parse_decimal(unit_price),
            "amount": _parse_decimal(amount),
        })
    return items


def extract_invoice(path: Path) -> ExtractedInvoice:
    text = _extract_text(path)
    extracted = ExtractedInvoice(raw_text=text)

    invoice_number = _label_value(text, ("invoice number", "invoice no", "invoice #", "invoice"))
    invoice_date = _parse_date(_label_value(text, ("invoice date", "date")))
    due_date = _parse_date(_label_value(text, ("due date", "payment due")))
    supplier_name = _label_value(text, ("supplier", "vendor", "from"))
    supplier_address = _label_value(text, ("supplier address", "vendor address"))
    supplier_email = _label_value(text, ("supplier email", "vendor email", "email"))
    customer_name = _label_value(text, ("customer", "bill to", "billed to"))
    customer_address = _label_value(text, ("customer address", "ship to", "billing address"))
    subtotal = _parse_decimal(_label_value(text, ("subtotal", "sub total")))
    tax = _parse_decimal(_label_value(text, ("tax", "vat", "sales tax")))
    discount = _parse_decimal(_label_value(text, ("discount", "discount amount")))
    total = _parse_decimal(_label_value(text, ("total due", "amount due", "grand total", "invoice total", "total")))
    payment_terms = _label_value(text, ("payment terms", "terms"))

    import pycountry

    currency = None
    for candidate in re.findall(r"\b[A-Z]{3}\b", text.upper(), re.IGNORECASE):
        if pycountry.currencies.get(alpha_3=candidate) is not None:
            currency = candidate
            break

    validated = InvoiceDataSchema(
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        due_date=due_date,
        supplier_name=supplier_name,
        supplier_address=supplier_address,
        supplier_email=supplier_email,
        customer_name=customer_name,
        customer_address=customer_address,
        subtotal=subtotal,
        tax=tax,
        discount=discount,
        total=total,
        payment_terms=payment_terms,
        currency=currency,
        line_items=_parse_line_items(text),
    )

    extracted.invoice_number = validated.invoice_number
    extracted.invoice_date = validated.invoice_date
    extracted.due_date = validated.due_date
    extracted.supplier_name = validated.supplier_name
    extracted.supplier_address = validated.supplier_address
    extracted.supplier_email = validated.supplier_email
    extracted.customer_name = validated.customer_name
    extracted.customer_address = validated.customer_address
    extracted.subtotal = validated.subtotal
    extracted.tax = validated.tax
    extracted.discount = validated.discount
    extracted.total = validated.total
    extracted.currency = validated.currency
    extracted.payment_terms = validated.payment_terms
    extracted.line_items = [item.model_dump() for item in validated.line_items]

    values = {
        "invoice_number": validated.invoice_number,
        "invoice_date": validated.invoice_date,
        "supplier_name": validated.supplier_name,
        "customer_name": validated.customer_name,
        "subtotal": validated.subtotal,
        "tax": validated.tax,
        "total": validated.total,
        "currency": validated.currency,
        "line_items": extracted.line_items,
    }
    extracted.confidence = {name: (0.85 if value is not None else 0.0) for name, value in values.items()}
    return extracted


def extract_invoice_with_llm(path: Path, provider=None) -> ExtractedInvoice:
    extracted = extract_invoice(path)
    if provider is None or not extracted.raw_text.strip():
        return extracted

    try:
        from app.services.llm_extraction import extract_with_provider

        result = extract_with_provider(provider, extracted.raw_text)
        llm_invoice = result.invoice

        for field_name in (
            "invoice_number", "invoice_date", "due_date", "supplier_name", "supplier_address",
            "supplier_email", "customer_name", "customer_address", "subtotal", "tax", "discount",
            "total", "currency", "payment_terms",
        ):
            llm_value = getattr(llm_invoice, field_name)
            if llm_value is not None:
                setattr(extracted, field_name, llm_value)

        if llm_invoice.line_items:
            extracted.line_items = [item.model_dump() for item in llm_invoice.line_items]

        extracted.confidence.update(result.confidence)
        extracted.llm_used = True
        extracted.llm_provider = result.provider
    except Exception as exc:
        extracted.llm_used = False
        extracted.llm_error = f"{type(exc).__name__}: {exc}"
        logger.error(
            "LLM invoice extraction failed with %s: %s",
            type(exc).__name__,
            str(exc),
        )

    return extracted
