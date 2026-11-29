from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.invoice import ExtractionMetadataSchema, InvoiceDataSchema


def test_invoice_schema_accepts_structured_values() -> None:
    invoice = InvoiceDataSchema(
        invoice_number="INV-100",
        invoice_date="2026-11-27",
        supplier_name="Example Supplier",
        customer_name="Example Customer",
        subtotal=Decimal("90.00"),
        tax=Decimal("10.00"),
        total=Decimal("100.00"),
        currency="usd",
        line_items=[{
            "description": "Consulting",
            "quantity": 2,
            "unit_price": Decimal("45.00"),
            "amount": Decimal("90.00"),
        }],
    )

    assert invoice.invoice_date.isoformat() == "2026-11-27"
    assert invoice.currency == "USD"
    assert invoice.total == Decimal("100.00")
    assert len(invoice.line_items) == 1


def test_invoice_schema_preserves_missing_values_as_null() -> None:
    invoice = InvoiceDataSchema()

    assert invoice.invoice_number is None
    assert invoice.invoice_date is None
    assert invoice.line_items == []


@pytest.mark.parametrize("invalid_value", ["2026/11/27", "27-11-2026", "2026-02-30"])
def test_invoice_schema_rejects_invalid_dates(invalid_value: str) -> None:
    with pytest.raises(ValidationError):
        InvoiceDataSchema(invoice_date=invalid_value)


def test_invoice_schema_rejects_invalid_currency() -> None:
    with pytest.raises(ValidationError):
        InvoiceDataSchema(currency="NOPE")


def test_invoice_schema_accepts_llm_additional_fields() -> None:
    invoice = InvoiceDataSchema(
        due_date="2026-12-15",
        supplier_address="10 Market Street",
        supplier_email="billing@example.com",
        customer_address="20 High Street",
        discount=Decimal("25.00"),
        payment_terms="Net 30",
        line_items=[{
            "description": "Consulting",
            "quantity": 1,
            "tax_rate": Decimal("20.00"),
            "amount": Decimal("120.00"),
        }],
    )

    assert invoice.due_date.isoformat() == "2026-12-15"
    assert invoice.supplier_email == "billing@example.com"
    assert invoice.discount == Decimal("25.00")
    assert invoice.line_items[0].tax_rate == Decimal("20.00")


def test_invoice_schema_rejects_negative_monetary_values() -> None:
    with pytest.raises(ValidationError):
        InvoiceDataSchema(total=-1)


def test_extraction_metadata_is_separate_and_validated() -> None:
    metadata = ExtractionMetadataSchema(
        confidence={"invoice_number": 0.95},
        validation={"is_valid": True},
        corrected_fields=["invoice_number"],
    )

    assert metadata.confidence == {"invoice_number": 0.95}


def test_extraction_metadata_rejects_invalid_confidence() -> None:
    with pytest.raises(ValidationError):
        ExtractionMetadataSchema(confidence={"total": 1.2})
