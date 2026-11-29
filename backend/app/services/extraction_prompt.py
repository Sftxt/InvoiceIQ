EXTRACTION_PROMPT = """You extract structured data from invoice text.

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
"""


def build_extraction_prompt(invoice_text: str) -> str:
    return EXTRACTION_PROMPT.replace("<INVOICE_TEXT>", invoice_text)
