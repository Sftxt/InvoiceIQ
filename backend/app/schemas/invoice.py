from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

import pycountry


class InvoiceLineItemSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = None
    quantity: Decimal | None = Field(default=None, ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    tax_rate: Decimal | None = Field(default=None, ge=0)
    amount: Decimal | None = Field(default=None, ge=0)


class InvoiceDataSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invoice_number: str | None = None
    invoice_date: date | None = None
    due_date: date | None = None
    supplier_name: str | None = None
    supplier_address: str | None = None
    supplier_email: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    subtotal: Decimal | None = Field(default=None, ge=0)
    tax: Decimal | None = Field(default=None, ge=0)
    discount: Decimal | None = Field(default=None, ge=0)
    total: Decimal | None = Field(default=None, ge=0)
    currency: str | None = None
    payment_terms: str | None = None
    line_items: list[InvoiceLineItemSchema] = Field(default_factory=list)

    @field_validator("invoice_date", "due_date", mode="before")
    @classmethod
    def validate_invoice_date(cls, value: object) -> object:
        if value is None:
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                parsed = date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError("invoice_date must use YYYY-MM-DD") from exc
            if parsed.isoformat() != value:
                raise ValueError("invoice_date must use YYYY-MM-DD")
            return parsed
        raise ValueError("invoice_date must be a YYYY-MM-DD string or date")

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        code = value.upper()
        if pycountry.currencies.get(alpha_3=code) is None:
            raise ValueError("currency must be a valid ISO 4217 code")
        return code


class InvoiceUpdateSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data: InvoiceDataSchema
    corrected_fields: list[str] = Field(default_factory=list)


class InvoiceAuditEventSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    event_type: str
    previous_values: dict[str, Any]
    updated_values: dict[str, Any]
    created_at: datetime


class ExtractionMetadataSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confidence: dict[str, float] = Field(default_factory=dict)
    validation: dict[str, Any] = Field(default_factory=dict)
    corrected_fields: list[str] = Field(default_factory=list)
    extracted_at: datetime | None = None

    @field_validator("confidence")
    @classmethod
    def validate_confidence(cls, value: dict[str, float]) -> dict[str, float]:
        for field_name, score in value.items():
            if not 0 <= score <= 1:
                raise ValueError(f"confidence for {field_name} must be between 0 and 1")
        return value
