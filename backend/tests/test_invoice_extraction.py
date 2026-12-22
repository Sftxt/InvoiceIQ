from decimal import Decimal

from app.schemas.invoice import InvoiceDataSchema
from app.services.invoice_extraction import extract_invoice, extract_invoice_with_llm
from app.services.llm_extraction import LLMTimeoutError


def test_extracts_common_invoice_fields(monkeypatch, tmp_path) -> None:
    text = """
Invoice Number: INV-2026-041
Invoice Date: 2026-11-28
Supplier: Northstar Office Services
Bill To: Example Holdings
Subtotal: USD 1,000.00
Tax: USD 200.00
Consulting services 2 450.00 900.00
Software license 1 100.00 100.00
Total: USD 1,200.00
"""
    monkeypatch.setattr("app.services.invoice_extraction._extract_text", lambda _path: text)

    result = extract_invoice(tmp_path / "invoice.pdf")

    assert result.invoice_number == "INV-2026-041"
    assert result.invoice_date.isoformat() == "2026-11-28"
    assert result.supplier_name == "Northstar Office Services"
    assert result.customer_name == "Example Holdings"
    assert result.subtotal == Decimal("1000.00")
    assert result.tax == Decimal("200.00")
    assert result.total == Decimal("1200.00")
    assert result.currency == "USD"
    assert result.confidence["invoice_number"] == 0.85
    assert len(result.line_items) == 2
    assert result.line_items[0]["description"] == "Consulting services"
    assert result.line_items[0]["quantity"] == 2
    assert result.line_items[0]["amount"] == Decimal("900.00")


def test_llm_success_overrides_supported_phase5_fields(monkeypatch, tmp_path) -> None:
    text = "Invoice Number: INV-1\nSupplier: Phase 5 Vendor\nTotal: 50.00 USD"
    monkeypatch.setattr("app.services.invoice_extraction._extract_text", lambda _path: text)

    class SuccessfulProvider:
        def extract(self, raw_text: str):
            from app.services.llm_extraction import LLMExtractionResult

            return LLMExtractionResult(
                invoice=InvoiceDataSchema(
                    invoice_number="INV-LLM-1",
                    supplier_name="LLM Vendor",
                    due_date="2026-12-31",
                    total=Decimal("75.00"),
                    currency="USD",
                    line_items=[{"description": "LLM line", "quantity": 1, "amount": Decimal("75.00")}],
                ),
                confidence={"invoice_number": 0.91},
                provider="openai-compatible",
            )

    result = extract_invoice_with_llm(tmp_path / "invoice.pdf", SuccessfulProvider())

    assert result.invoice_number == "INV-LLM-1"
    assert result.supplier_name == "LLM Vendor"
    assert result.due_date.isoformat() == "2026-12-31"
    assert result.total == Decimal("75.00")
    assert result.llm_used is True
    assert result.confidence["invoice_number"] == 0.91
    assert result.line_items[0]["description"] == "LLM line"


def test_llm_failure_preserves_phase5_fallback(monkeypatch, tmp_path) -> None:
    text = "Invoice Number: INV-FALLBACK\nTotal: 50.00 USD"
    monkeypatch.setattr("app.services.invoice_extraction._extract_text", lambda _path: text)

    class FailingProvider:
        def extract(self, raw_text: str):
            raise LLMTimeoutError("timed out")

    result = extract_invoice_with_llm(tmp_path / "invoice.pdf", FailingProvider())

    assert result.invoice_number == "INV-FALLBACK"
    assert result.total == Decimal("50.00")
    assert result.llm_used is False
    assert "LLMTimeoutError" in (result.llm_error or "")


def test_llm_failure_is_logged_without_changing_fallback(monkeypatch, tmp_path, caplog) -> None:
    text = "Invoice Number: INV-LOGGED\nTotal: 50.00 USD"
    monkeypatch.setattr("app.services.invoice_extraction._extract_text", lambda _path: text)

    class FailingProvider:
        def extract(self, raw_text: str):
            raise RuntimeError("Gemini diagnostic message")

    result = extract_invoice_with_llm(tmp_path / "invoice.pdf", FailingProvider())

    assert result.invoice_number == "INV-LOGGED"
    assert result.total == Decimal("50.00")
    assert result.llm_used is False
    assert "RuntimeError: Gemini diagnostic message" in caplog.text


def test_missing_fields_remain_none(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("app.services.invoice_extraction._extract_text", lambda _path: "Receipt")

    result = extract_invoice(tmp_path / "receipt.png")

    assert result.invoice_number is None
    assert result.total is None
    assert result.currency is None
