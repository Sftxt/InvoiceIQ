# AI-Assisted Development and Extraction Disclosure

## Gemini invoice extraction

The application can use Google's Gemini native API for invoice text extraction. The provider uses:

- `EXTRACTION_PROVIDER=gemini`
- `EXTRACTION_API_KEY`
- `EXTRACTION_MODEL`
- `EXTRACTION_BASE_URL`
- `EXTRACTION_TIMEOUT_SECONDS`

The backend also supports `openai-compatible` provider mode. The provider class is in `backend/app/services/llm_extraction.py`; provider selection is in `create_provider`.

Gemini is not guaranteed to be enabled in every deployment. It requires a valid key and an account-supported model. API credentials are kept in `backend/.env`, which is ignored by Git. The key previously exposed in source/local configuration must be revoked and replaced.

## Local OCR and parsing

Before LLM extraction, the system:

1. Extracts text from digital PDFs with PyMuPDF.
2. Rasterizes scanned PDF pages and uses Tesseract/Pytesseract OCR.
3. Uses Pillow and Tesseract for PNG/JPG/JPEG files.
4. Runs regex and label-based fallback parsing.

The local parser remains the fallback. LLM failure does not discard already parsed Phase 5 values.

## Structured prompt

The actual prompt is defined in `backend/app/services/extraction_prompt.py`. It is included below exactly in substance:

```text
You extract structured data from invoice text.

Return JSON only. Never wrap the JSON in Markdown or prose.
Extract only values explicitly supported by the supplied text.
Use null for missing, uncertain, ambiguous, or unsupported values.
Do not infer, complete, or hallucinate values.

Distinguish invoice date from due date.
Distinguish subtotal, tax amount, discount, and grand total.
Preserve the original ISO 4217 currency code.
Use supplier_name for vendor name, supplier_address for vendor address,
and supplier_email for vendor email.

Return these exact keys:
{
  "invoice_number": null,
  "invoice_date": null,
  "due_date": null,
  "supplier_name": null,
  "supplier_address": null,
  "supplier_email": null,
  "customer_name": null,
  "customer_address": null,
  "subtotal": null,
  "tax": null,
  "discount": null,
  "total": null,
  "currency": null,
  "payment_terms": null,
  "line_items": [
    {
      "description": null,
      "quantity": null,
      "unit_price": null,
      "tax_rate": null,
      "amount": null
    }
  ]
}

Dates must use YYYY-MM-DD. Money values must be JSON numbers or strings without symbols.
Line item amount is the line total. Use null when a line item field is unavailable.
Do not add keys. Do not include model confidence in the JSON.

Invoice text:
<INVOICE_TEXT>
```

The implementation replaces `<INVOICE_TEXT>` with OCR or extracted text.

## Structured output and validation

`InvoiceDataSchema` uses Pydantic to:

- Reject extra keys.
- Require strict ISO `YYYY-MM-DD` invoice/due dates.
- Normalize valid currency codes to uppercase.
- Reject currency codes not recognized by `pycountry`.
- Reject negative monetary values and line-item values.
- Preserve missing values as `null`.

The confidence data is a separate provider value and is not treated as independent arithmetic or document validation.

Approval validation additionally requires:

- Invoice number
- Invoice date
- Supplier name
- Currency
- Total


## AI-assisted coding disclosure

GitHub Copilot and Pylance-assisted tools were used to help inspect code, implement features, repair issues, and generate documentation. Human review was used for source edits, test commands, migrations, browser verification, and final repository checks.

## Human responsibilities

Gemini output is not automatically approved. A reviewer must inspect extracted values and line items, make corrections, save changes, and approve the record. OCR quality, document ambiguity, model availability, and malformed extraction responses remain human-review concerns.

## Security precautions

- Never commit API keys or JWT secrets.
- Revoke exposed credentials immediately.
- Use a unique, random production JWT secret.
- Restrict Gemini key usage and billing limits.
- Do not include real customer invoices or personal data in public demos.
