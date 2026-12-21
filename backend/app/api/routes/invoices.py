from datetime import datetime, timezone
import logging
from pathlib import Path

from fastapi import APIRouter, Body, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response

import pymupdf
from PIL import Image
from io import BytesIO
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.api.routes.auth import get_current_user
from app.models.document import Document
from app.models.invoice import Invoice, InvoiceAuditEvent, InvoiceExtractionMetadata, InvoiceLineItem
from app.models.user import User
from app.schemas.document import DocumentUploadResponse
from app.schemas.invoice import ExtractionMetadataSchema, InvoiceAuditEventSchema, InvoiceDataSchema, InvoiceUpdateSchema
from pydantic import BaseModel, ConfigDict, Field
from app.services.document_storage import (
    DocumentStorageError,
    get_document_storage,
    temporary_document,
    validate_content,
    validate_filename,
)
from app.services.invoice_extraction import extract_invoice_with_llm
from app.services.llm_extraction import create_provider

router = APIRouter(prefix="/invoices", tags=["invoices"])
logger = logging.getLogger(__name__)


class InvoiceExtractionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    status: str
    document_id: str | None
    data: InvoiceDataSchema
    approved: bool = False
    approved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    metadata: ExtractionMetadataSchema | None = None
    audit_events: list[InvoiceAuditEventSchema] = Field(default_factory=list)


class InvoiceListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[InvoiceExtractionResponse]
    total: int
    page: int
    page_size: int


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_invoice(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required")

    try:
        suffix = validate_filename(file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    settings = get_settings()
    content = await file.read(settings.max_upload_size_bytes + 1)
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the maximum allowed size")

    try:
        content_type = validate_content(file.content_type or "", suffix, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    storage = get_document_storage(settings)
    try:
        storage_reference, document_id = storage.upload(content, suffix, content_type)
    except DocumentStorageError as exc:
        raise HTTPException(status_code=502, detail="Document storage is unavailable") from exc

    try:
        document = Document(
            id=document_id,
            original_filename=file.filename[:255],
            content_type=content_type,
            size_bytes=len(content),
            storage_path=storage_reference,
            status="processing",
        )
        invoice = Invoice(
            id=document_id,
            status="processing",
            source="upload",
            document_id=document_id,
            user_id=current_user.id,
        )
        db.add(document)
        db.add(invoice)
        invoice.audit_events.append(InvoiceAuditEvent(
            event_type="created",
            previous_values={},
            updated_values={"status": "processing", "source": "upload"},
        ))
        db.commit()
        db.refresh(document)

        try:
            provider = create_provider(settings)
            with temporary_document(storage, storage_reference, suffix) as extraction_path:
                extracted = extract_invoice_with_llm(extraction_path, provider)
            invoice.invoice_number = extracted.invoice_number
            invoice.invoice_date = extracted.invoice_date
            invoice.due_date = extracted.due_date
            invoice.supplier_name = extracted.supplier_name
            invoice.supplier_address = extracted.supplier_address
            invoice.supplier_email = extracted.supplier_email
            invoice.customer_name = extracted.customer_name
            invoice.customer_address = extracted.customer_address
            invoice.subtotal = extracted.subtotal
            invoice.tax = extracted.tax
            invoice.discount = extracted.discount
            invoice.total = extracted.total
            invoice.currency = extracted.currency
            invoice.payment_terms = extracted.payment_terms
            invoice.line_items = [
                InvoiceLineItem(
                    position=index,
                    description=item.get("description"),
                    quantity=item.get("quantity"),
                    unit_price=item.get("unit_price"),
                    tax_rate=item.get("tax_rate"),
                    amount=item.get("amount"),
                )
                for index, item in enumerate(extracted.line_items)
            ]
            invoice.status = "needs_review" if extracted.raw_text else "failed"
            document.status = invoice.status
            invoice.extraction_metadata = InvoiceExtractionMetadata(
                confidence=extracted.confidence,
                validation={
                    "raw_text": extracted.raw_text,
                    "has_text": bool(extracted.raw_text),
                    "llm_used": extracted.llm_used,
                    "llm_provider": extracted.llm_provider,
                    "llm_error": extracted.llm_error,
                },
                corrected_fields=[],
                extracted_at=datetime.now(timezone.utc),
            )
            _record_audit(invoice, "processed", {}, _invoice_values(invoice))
        except Exception:
            invoice.status = "failed"
            document.status = "failed"
            invoice.extraction_metadata = InvoiceExtractionMetadata(
                confidence={},
                validation={"raw_text": "", "has_text": False, "error": "Extraction failed"},
                corrected_fields=[],
                extracted_at=datetime.now(timezone.utc),
            )
            _record_audit(invoice, "extraction_failed", {}, _invoice_values(invoice))

        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        if "storage_reference" in locals():
            try:
                storage.delete(storage_reference)
            except Exception:
                logger.exception("Failed to clean uploaded document after database failure")
        raise

    return DocumentUploadResponse(
        document_id=document.id,
        status=document.status,
        filename=document.original_filename,
        content_type=document.content_type,
        size_bytes=document.size_bytes,
        created_at=document.created_at,
    )


def _invoice_response(invoice: Invoice) -> InvoiceExtractionResponse:
    data = InvoiceDataSchema(
        invoice_number=invoice.invoice_number,
        invoice_date=invoice.invoice_date,
        due_date=invoice.due_date,
        supplier_name=invoice.supplier_name,
        supplier_address=invoice.supplier_address,
        supplier_email=invoice.supplier_email,
        customer_name=invoice.customer_name,
        customer_address=invoice.customer_address,
        subtotal=invoice.subtotal,
        tax=invoice.tax,
        discount=invoice.discount,
        total=invoice.total,
        currency=invoice.currency,
        payment_terms=invoice.payment_terms,
        line_items=[
            {
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "tax_rate": item.tax_rate,
                "amount": item.amount,
            }
            for item in invoice.line_items
        ],
    )
    metadata = None
    if invoice.extraction_metadata is not None:
        metadata = ExtractionMetadataSchema(
            confidence=invoice.extraction_metadata.confidence,
            validation=invoice.extraction_metadata.validation,
            corrected_fields=invoice.extraction_metadata.corrected_fields,
            extracted_at=invoice.extraction_metadata.extracted_at,
        )
    audit_events = [
        InvoiceAuditEventSchema(
            id=event.id,
            event_type=event.event_type,
            previous_values=event.previous_values,
            updated_values=event.updated_values,
            created_at=event.created_at,
        )
        for event in invoice.audit_events
    ]
    return InvoiceExtractionResponse(
        id=invoice.id,
        status=invoice.status,
        document_id=invoice.document_id,
        data=data,
        approved=invoice.approved,
        approved_at=invoice.approved_at,
        created_at=invoice.created_at,
        updated_at=invoice.updated_at,
        metadata=metadata,
        audit_events=audit_events,
    )


@router.get("", response_model=InvoiceListResponse)
def list_invoices(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceListResponse:
    if status_filter is not None:
        allowed_statuses = {"processing", "needs_review", "completed", "failed"}
        if status_filter not in allowed_statuses:
            raise HTTPException(status_code=422, detail="Invalid invoice status")

    query = db.query(Invoice).filter(Invoice.user_id == current_user.id)
    if status_filter is not None:
        query = query.filter(Invoice.status == status_filter)

    total = query.with_entities(func.count(Invoice.id)).scalar() or 0
    invoices = query.order_by(Invoice.updated_at.desc(), Invoice.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return InvoiceListResponse(
        items=[_invoice_response(invoice) for invoice in invoices],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{invoice_id}/audit", response_model=list[InvoiceAuditEventSchema])
def list_invoice_audit(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[InvoiceAuditEventSchema]:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return [
        InvoiceAuditEventSchema(
            id=event.id,
            event_type=event.event_type,
            previous_values=event.previous_values,
            updated_values=event.updated_values,
            created_at=event.created_at,
        )
        for event in invoice.audit_events
    ]


@router.get("/{invoice_id}", response_model=InvoiceExtractionResponse)
def get_invoice(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> InvoiceExtractionResponse:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return _invoice_response(invoice)


def _get_owned_invoice(db: Session, invoice_id: str, current_user: User) -> Invoice:
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.user_id == current_user.id).first()
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    return invoice


def _invoice_values(invoice: Invoice) -> dict:
    data = _invoice_response(invoice).data
    values = data.model_dump(mode="json")
    values["status"] = invoice.status
    values["approved"] = invoice.approved
    return values


def _record_audit(invoice: Invoice, event_type: str, previous_values: dict, updated_values: dict) -> None:
    invoice.audit_events.append(InvoiceAuditEvent(
        event_type=event_type,
        previous_values=previous_values,
        updated_values=updated_values,
    ))


def _apply_invoice_correction(invoice: Invoice, payload: InvoiceUpdateSchema) -> None:
    data = payload.data
    invoice.invoice_number = data.invoice_number
    invoice.invoice_date = data.invoice_date
    invoice.due_date = data.due_date
    invoice.supplier_name = data.supplier_name
    invoice.supplier_address = data.supplier_address
    invoice.supplier_email = data.supplier_email
    invoice.customer_name = data.customer_name
    invoice.customer_address = data.customer_address
    invoice.subtotal = data.subtotal
    invoice.tax = data.tax
    invoice.discount = data.discount
    invoice.total = data.total
    invoice.currency = data.currency
    invoice.payment_terms = data.payment_terms

    invoice.line_items = [
        InvoiceLineItem(
            position=index,
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
            tax_rate=item.tax_rate,
            amount=item.amount,
        )
        for index, item in enumerate(data.line_items)
    ]

    if invoice.extraction_metadata is None:
        invoice.extraction_metadata = InvoiceExtractionMetadata(
            confidence={},
            validation={"raw_text": "", "has_text": False},
            corrected_fields=[],
        )
    invoice.extraction_metadata.corrected_fields = list(dict.fromkeys(payload.corrected_fields))


@router.patch("/{invoice_id}", response_model=InvoiceExtractionResponse)
def update_invoice(
    invoice_id: str,
    payload: InvoiceUpdateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceExtractionResponse:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice.approved or invoice.status == "completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approved invoices cannot be edited")

    allowed_fields = {
        "invoice_number", "invoice_date", "due_date", "supplier_name", "supplier_address",
        "supplier_email", "customer_name", "customer_address", "subtotal", "tax", "discount",
        "total", "currency", "payment_terms", "line_items",
    }
    invalid_fields = [
        field_name for field_name in payload.corrected_fields
        if field_name not in allowed_fields and not field_name.startswith("line_items.")
    ]
    if invalid_fields:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid corrected fields: {', '.join(invalid_fields)}")

    try:
        previous_values = _invoice_values(invoice)
        _apply_invoice_correction(invoice, payload)
        invoice.status = "needs_review"
        _record_audit(invoice, "corrected", previous_values, _invoice_values(invoice))
        db.commit()
        db.refresh(invoice)
    except Exception:
        db.rollback()
        raise

    return _invoice_response(invoice)


@router.post("/{invoice_id}/approve", response_model=InvoiceExtractionResponse)
def approve_invoice(
    invoice_id: str,
    payload: InvoiceUpdateSchema | None = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceExtractionResponse:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    if invoice.approved or invoice.status == "completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invoice is already approved")

    effective = payload.data if payload is not None else _invoice_response(invoice).data

    missing = [
        field_name
        for field_name, value in {
            "invoice_number": effective.invoice_number,
            "invoice_date": effective.invoice_date,
            "supplier_name": effective.supplier_name,
            "currency": effective.currency,
            "total": effective.total,
        }.items()
        if value is None
    ]
    if missing:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Missing required approval fields: {', '.join(missing)}")

    previous_values = _invoice_values(invoice)
    if payload is not None:
        _apply_invoice_correction(invoice, payload)
    invoice.status = "completed"
    invoice.approved = True
    invoice.approved_at = datetime.now(timezone.utc)
    try:
        _record_audit(invoice, "approved", previous_values, _invoice_values(invoice))
        db.commit()
        db.refresh(invoice)
    except Exception:
        db.rollback()
        raise

    return _invoice_response(invoice)


@router.get("/{invoice_id}/document")
def get_invoice_document(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Response:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    document = db.get(Document, invoice.document_id) if invoice.document_id else None
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice document not found")

    try:
        content = get_document_storage(get_settings()).download(document.storage_path)
    except DocumentStorageError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document file not found") from exc

    filename = document.original_filename.replace('"', "").replace("\r", "").replace("\n", "")
    headers = {"Content-Disposition": f'inline; filename="{filename}"'}
    return Response(content=content, media_type=document.content_type, headers=headers)


@router.get("/{invoice_id}/document/preview")
def get_invoice_document_preview(
    invoice_id: str,
    page: int = 1,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")

    document = db.get(Document, invoice.document_id) if invoice.document_id else None
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice document not found")

    suffix = Path(document.original_filename).suffix.lower()
    try:
        storage = get_document_storage(get_settings())
        with temporary_document(storage, document.storage_path, suffix) as path:
            content = path.read_bytes()
            if suffix in {".png", ".jpg", ".jpeg"}:
                return Response(content=content, media_type=document.content_type)

            if suffix in {".tif", ".tiff"}:
                with Image.open(path) as image:
                    image.seek(0)
                    output = BytesIO()
                    image.convert("RGB").save(output, format="PNG")
                return Response(content=output.getvalue(), media_type="image/png")

            if suffix != ".pdf":
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Preview is unsupported for this document type")

            with pymupdf.open(path) as pdf:
                page_index = max(0, page - 1)
                if page_index >= len(pdf):
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF page not found")
                pixmap = pdf[page_index].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
                image_bytes = pixmap.tobytes("png")
    except DocumentStorageError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document file not found") from exc

    return Response(content=image_bytes, media_type="image/png")


@router.post("/{invoice_id}/process", response_model=InvoiceExtractionResponse)
def process_invoice(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> InvoiceExtractionResponse:
    invoice = _get_owned_invoice(db, invoice_id, current_user)
    if invoice is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    if invoice.approved or invoice.status == "completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Approved invoices cannot be reprocessed")

    document = db.get(Document, invoice.document_id) if invoice.document_id else None
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Uploaded document not found")

    try:
        settings = get_settings()
        provider = create_provider(settings)
        suffix = Path(document.original_filename).suffix.lower()
        storage = get_document_storage(settings)
        with temporary_document(storage, document.storage_path, suffix) as extraction_path:
            extracted = extract_invoice_with_llm(extraction_path, provider)
        invoice.invoice_number = extracted.invoice_number
        invoice.invoice_date = extracted.invoice_date
        invoice.due_date = extracted.due_date
        invoice.supplier_name = extracted.supplier_name
        invoice.supplier_address = extracted.supplier_address
        invoice.supplier_email = extracted.supplier_email
        invoice.customer_name = extracted.customer_name
        invoice.customer_address = extracted.customer_address
        invoice.subtotal = extracted.subtotal
        invoice.tax = extracted.tax
        invoice.discount = extracted.discount
        invoice.total = extracted.total
        invoice.currency = extracted.currency
        invoice.payment_terms = extracted.payment_terms
        invoice.status = "needs_review" if extracted.raw_text else "failed"
        document.status = invoice.status
        invoice.line_items = [
            InvoiceLineItem(
                position=index,
                description=item.get("description"),
                quantity=item.get("quantity"),
                unit_price=item.get("unit_price"),
                tax_rate=item.get("tax_rate"),
                amount=item.get("amount"),
            )
            for index, item in enumerate(extracted.line_items)
        ]
        invoice.extraction_metadata = InvoiceExtractionMetadata(
            confidence=extracted.confidence,
            validation={
                "raw_text": extracted.raw_text,
                "has_text": bool(extracted.raw_text),
                "llm_used": extracted.llm_used,
                "llm_provider": extracted.llm_provider,
                "llm_error": extracted.llm_error,
            },
            corrected_fields=[],
            extracted_at=datetime.now(timezone.utc),
        )
        _record_audit(invoice, "processed", {}, _invoice_values(invoice))
        db.commit()
        db.refresh(invoice)
    except Exception:
        db.rollback()
        invoice.status = "failed"
        document.status = "failed"
        invoice.extraction_metadata = InvoiceExtractionMetadata(
            confidence={},
            validation={"raw_text": "", "has_text": False, "error": "Extraction failed"},
            corrected_fields=[],
            extracted_at=datetime.now(timezone.utc),
        )
        db.commit()
        db.refresh(invoice)

    return _invoice_response(invoice)
