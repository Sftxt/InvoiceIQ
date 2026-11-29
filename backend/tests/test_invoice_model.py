from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.database import create_database_engine
from app.models import Base, Invoice, InvoiceExtractionMetadata, InvoiceLineItem


def test_invoice_model_persists_line_items_and_separate_metadata() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    try:
        with Session(engine) as session:
            invoice = Invoice(
                invoice_number="INV-200",
                status="needs_review",
                currency="USD",
                line_items=[InvoiceLineItem(description="Service", quantity=1, tax_rate=Decimal("20.00"), amount=50)],
                due_date=date(2026, 12, 31),
                supplier_address="10 Market Street",
                supplier_email="billing@example.com",
                customer_address="20 High Street",
                discount=Decimal("10.00"),
                payment_terms="Net 30",
                extraction_metadata=InvoiceExtractionMetadata(
                    confidence={"invoice_number": 0.9},
                    validation={"is_valid": True},
                    corrected_fields=[],
                ),
            )
            session.add(invoice)
            session.commit()

            stored = session.get(Invoice, invoice.id)
            assert stored is not None
            assert stored.invoice_number == "INV-200"
            assert len(stored.line_items) == 1
            assert stored.line_items[0].description == "Service"
            assert stored.extraction_metadata is not None
            assert stored.extraction_metadata.confidence == {"invoice_number": 0.9}
            assert stored.due_date == date(2026, 12, 31)
            assert stored.supplier_address == "10 Market Street"
            assert stored.supplier_email == "billing@example.com"
            assert stored.customer_address == "20 High Street"
            assert stored.discount == Decimal("10.00")
            assert stored.payment_terms == "Net 30"
            assert stored.line_items[0].tax_rate == Decimal("20.00")
    finally:
        engine.dispose()
