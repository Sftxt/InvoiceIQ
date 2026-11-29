# 5–8 Minute Demonstration Script

## 1. Introduction (30 seconds)

Open the InvoiceIQ dashboard and state: “InvoiceIQ is a React and FastAPI invoice review system. It combines local PDF/OCR parsing with optional Gemini or OpenAI-compatible extraction, Pydantic validation, invoice review, approval, audit history, and JWT authentication.”

## 2. Architecture (45 seconds)

Open `/docs` in Swagger or show [docs/architecture.md](architecture.md). Briefly show:

- React frontend
- FastAPI routes
- JWT and ownership checks
- File storage and SQLAlchemy persistence
- Local/PDF/OCR extraction
- Optional Gemini extraction
- Pydantic validation
- Review and audit workflow

## 3. Login and authentication (45 seconds)

Sign in with a reviewer or promoted admin account. Demonstrate that the top-right profile menu shows the account and role. Sign out and sign back in if needed to verify that JWT state restores the current user.

Do not display or record API keys, passwords, customer data, JWT tokens, or database contents.

## 4. Invoice upload (60 seconds)

Open **Upload Invoice**. Use a clear synthetic or approved demo PDF. Explain the accepted formats: PDF, PNG, JPG, and JPEG. The UI validates a 10 MB default limit and the backend validates filename, signature, content type, PDF page count, and image integrity.

Click **Create review record** and show the uploaded record opening in Invoice Review.

## 5. Gemini-powered extraction (45 seconds)

If Gemini is configured and the live key is available, explain that OCR/text extraction runs first, then the native Gemini provider receives the text through `generateContent`. If Gemini is not configured, demonstrate local parsing rather than claiming live AI extraction.

Point out extraction metadata or provider status only if it is visible and verified for the selected record.

## 6. Extracted data and validation (60 seconds)

On Invoice Review, show:

- Invoice number
- Invoice date and due date
- Supplier and customer details
- Currency
- Totals and line items
- Missing or null values
- Confidence where available

Explain that Pydantic rejects invalid dates, unsupported currencies, and negative monetary values. It does not currently validate duplicate invoices or subtotal/tax/line-total arithmetic.

## 7. Manual correction (45 seconds)

Change one visible extracted field and save it. Show the corrected-field state and the successful save response. Explain that approved invoices cannot be edited.

## 8. Approval (45 seconds)

Complete required fields if necessary. Required approval fields are invoice number, invoice date, supplier name, currency, and total. Approve the invoice and show the completed status.

Do not approve real customer invoices in a public demonstration.

## 9. Document preview and audit (60 seconds)

Return to the document preview. Demonstrate page navigation for a PDF and Zoom In/Out. Explain that uploaded PDFs are rasterized to PNG on the backend for a reliable preview.

Open the audit endpoint or describe the audit events if no audit screen exists in the UI. The backend stores creation, processed, corrected, approval, and extraction-failure event types.

## 10. Search and history (45 seconds)

Open **Invoice History**. Demonstrate invoice-number/supplier search, status filtering, date filtering, and sorting. State that search is currently performed in the React application over loaded API records, not by a server search endpoint.

## 11. API and tests (45 seconds)

Open Swagger and show authentication and invoice endpoints. Then summarize:

- 43 backend tests passed
- Frontend production build passed
- Frontend lint passed
- 0 frontend tests are configured
- No live labeled accuracy dataset or real OCR quality benchmark was run

## 12. Close (20 seconds)

Conclude with the verified capabilities and critical remaining work: spreadsheet/TIFF support, arithmetic and duplicate validation, server-side search, real background processing, frontend tests, and a labeled evaluation dataset.
