from io import BytesIO
from pathlib import Path

import openpyxl
import xlwt
import pytest
from PIL import Image

from app.services.document_storage import validate_content, validate_filename
from app.services.invoice_extraction import extract_invoice


def test_xlsx_multiple_worksheets_are_extracted(tmp_path: Path) -> None:
    path = tmp_path / "invoice.xlsx"
    workbook = openpyxl.Workbook()
    header = workbook.active
    header.title = "Details"
    header.append(["Invoice Number", "INV-XLSX-1"])
    header.append(["Invoice Date", "2026-11-28"])
    header.append(["Supplier", "Example XLSX Supplier"])
    header.append(["Customer", "Example Customer"])
    header.append(["Currency", "USD"])
    header.append(["Subtotal", "90.00"])
    header.append(["Tax", "10.00"])
    header.append(["Total", "100.00"])

    items = workbook.create_sheet("Line Items")
    items.append(["Description", "Quantity", "Unit Price", "Amount"])
    items.append(["Consulting", 2, 45.00, 90.00])
    workbook.save(path)

    invoice = extract_invoice(path)

    assert invoice.invoice_number == "INV-XLSX-1"
    assert invoice.invoice_date.isoformat() == "2026-11-28"
    assert invoice.supplier_name == "Example XLSX Supplier"
    assert invoice.customer_name == "Example Customer"
    assert invoice.currency == "USD"
    assert invoice.total == 100
    assert len(invoice.line_items) == 1


def test_xls_workbook_is_extracted(tmp_path: Path) -> None:
    path = tmp_path / "invoice.xls"
    workbook = xlwt.Workbook()
    sheet = workbook.add_sheet("Invoice")
    rows = [
        ("Invoice Number", "INV-XLS-1"),
        ("Invoice Date", "2026-11-29"),
        ("Supplier", "Example XLS Supplier"),
        ("Currency", "EUR"),
        ("Total", "75.00"),
    ]
    for row_index, row in enumerate(rows):
        for column_index, value in enumerate(row):
            sheet.write(row_index, column_index, value)
    workbook.save(str(path))

    invoice = extract_invoice(path)

    assert invoice.invoice_number == "INV-XLS-1"
    assert invoice.invoice_date.isoformat() == "2026-11-29"
    assert invoice.supplier_name == "Example XLS Supplier"
    assert invoice.currency == "EUR"
    assert invoice.total == 75


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_csv_encodings_are_extracted(tmp_path: Path, encoding: str) -> None:
    path = tmp_path / "invoice.csv"
    text = "Invoice Number,INV-CSV-1\nInvoice Date,2026-11-27\nSupplier,CSV Café Ltd\nCurrency,GBP\nTotal,125.50\nDescription,Quantity,Unit Price,Amount\nHosting,1,125.50,125.50\n"
    path.write_text(text, encoding=encoding)

    invoice = extract_invoice(path)

    assert invoice.invoice_number == "INV-CSV-1"
    assert invoice.invoice_date.isoformat() == "2026-11-27"
    assert invoice.supplier_name == "CSV Café Ltd"
    assert invoice.currency == "GBP"
    assert invoice.total == 125.5
    assert len(invoice.line_items) == 1
    assert invoice.line_items[0]["description"] == "Hosting"


def test_multipage_tiff_is_sent_to_ocr(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "invoice.tiff"
    first = Image.new("RGB", (400, 200), "white")
    second = Image.new("RGB", (400, 200), "white")
    first.save(path, format="TIFF", save_all=True, append_images=[second])

    import pytesseract

    calls = []

    def fake_ocr(_image):
        calls.append(True)
        return "Invoice Number: INV-TIFF-1\nInvoice Date: 2026-11-26\nSupplier: TIFF Supplier\nCurrency: USD\nTotal: 50.00"

    monkeypatch.setattr(pytesseract, "image_to_string", fake_ocr)

    invoice = extract_invoice(path)

    assert len(calls) == 2
    assert invoice.invoice_number == "INV-TIFF-1"
    assert invoice.invoice_date.isoformat() == "2026-11-26"
    assert invoice.supplier_name == "TIFF Supplier"
    assert invoice.currency == "USD"
    assert invoice.total == 50


def test_format_validation_rejects_empty_and_corrupt_workbooks() -> None:
    with pytest.raises(ValueError, match="empty"):
        validate_content("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx", b"")

    with pytest.raises(ValueError, match="do not match"):
        validate_content("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx", b"PK-not-a-workbook")

    with pytest.raises(ValueError, match="do not match"):
        validate_content("application/vnd.ms-excel", ".xls", b"not-an-xls")


def test_format_validation_accepts_xlsx_xls_csv_and_tiff(tmp_path: Path) -> None:
    workbook = openpyxl.Workbook()
    workbook.active.append(["Invoice Number", "INV-1"])
    output = BytesIO()
    workbook.save(output)
    assert validate_content("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx", output.getvalue()).startswith("application/")

    legacy = xlwt.Workbook()
    sheet = legacy.add_sheet("Sheet1")
    sheet.write(0, 0, "Invoice Number")
    sheet.write(0, 1, "INV-2")
    legacy_output = BytesIO()
    legacy.save(legacy_output)
    assert validate_content("application/vnd.ms-excel", ".xls", legacy_output.getvalue()) == "application/vnd.ms-excel"

    assert validate_content("text/csv", ".csv", "Invoice Number,INV-3\n".encode("utf-8-sig")) == "text/csv"

    tiff_output = BytesIO()
    Image.new("RGB", (20, 20), "white").save(tiff_output, format="TIFF")
    assert validate_content("image/tiff", ".tiff", tiff_output.getvalue()) == "image/tiff"


def test_incorrect_extension_is_rejected() -> None:
    with pytest.raises(ValueError, match="supported"):
        validate_filename("invoice.txt")

    with pytest.raises(ValueError, match="do not match"):
        validate_content("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx", b"not-xlsx")
