# InvoiceIQ Backend

FastAPI backend foundation. Invoice endpoints and database models are added in the following implementation phases.

## Setup

Use Python 3.11 or newer. From this directory, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and replace `USER` and `PASSWORD` with the local PostgreSQL role credentials. Create the `invoiceiq` database before running migrations or starting database-backed workflows. Never commit `.env`.

## Run

```powershell
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; OpenAPI docs are at `/docs`. `GET /api/health` reports whether PostgreSQL is reachable. The server can start without a database URL, but health reports `503` until the database is configured and available.

## Migrations and tests

```powershell
alembic upgrade head
pytest
```

The migration environment and the initial invoice data-model migration are configured. Phase 3 adds normalized invoice, line-item, and separate extraction-metadata tables.

## Phase 4: Document Uploads

`POST /api/invoices/upload` accepts PDF, PNG, JPG, JPEG, TIFF, XLSX, XLS, or CSV multipart uploads up to the configured size limit. Uploads are stored under generated UUID filenames; PostgreSQL stores document metadata and creates a processing invoice record. Configure `UPLOAD_DIR` and `MAX_UPLOAD_SIZE_MB` in `.env`.

## Phase 5: Document Extraction

Uploaded PDFs and images are processed after persistence. PDF text is extracted with PyMuPDF, then scanned pages and image files use Tesseract OCR when a local `tesseract` executable is available. Common invoice fields, line items, and ISO 4217 currency codes are validated by Pydantic before saving. Raw extracted text remains in separate extraction metadata.

Use `GET /api/invoices/{invoice_id}` to retrieve the structured invoice and metadata, or `POST /api/invoices/{invoice_id}/process` to rerun extraction. Documents without readable text remain in `failed` status; documents with text enter `needs_review`.

Install the Python dependencies and, for image/scanned-PDF OCR, install Tesseract on your system:

```powershell
python -m pip install -r requirements.txt
```

## Testing

```powershell
cd backend
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m alembic downgrade base
.venv/Scripts/python.exe -m alembic upgrade head
```

Frontend verification:

```powershell
npm run build
npm run lint
```

## Phase 6: LLM-Powered Invoice Extraction

Phase 5 text/OCR extraction remains the first step. When `EXTRACTION_PROVIDER=openai-compatible` and both an API key and model are configured, the raw text is sent to an OpenAI-compatible chat-completions endpoint. The provider response is parsed as JSON and validated against `InvoiceDataSchema` and `InvoiceLineItemSchema` before any database updates.

Supported provider fields include invoice/due dates, supplier and customer details, addresses and email, subtotal, tax, discount, grand total, currency, payment terms, and line-item tax rates. Missing or uncertain values remain `null`. The Phase 5 parser remains as fallback, and provider/API/timeout/validation failures are recorded in extraction metadata without corrupting the invoice record.

LLM configuration:

- `EXTRACTION_PROVIDER`: `local`, `none`, or `openai-compatible`; defaults to `local`.
- `EXTRACTION_API_KEY`: provider API key; never hardcode or commit this value.
- `EXTRACTION_MODEL`: chat-completions model name.
- `EXTRACTION_BASE_URL`: OpenAI-compatible API base URL; defaults to `https://api.openai.com/v1`.
- `EXTRACTION_TIMEOUT_SECONDS`: provider timeout in seconds; defaults to `30`.

Use `backend/.env.example` as the configuration template. Real extraction requests are disabled unless `EXTRACTION_PROVIDER=openai-compatible` and credentials are present. Tests mock all external HTTP calls and do not require a real key.

## Phase 7: Invoice Review, Correction and Approval

The backend exposes invoice review operations through `/api/invoices`:

- `GET /api/invoices` lists invoices with optional `status`, `page`, and `page_size` filters.
- `GET /api/invoices/{invoice_id}` retrieves invoice data, line items, and extraction metadata.
- `PATCH /api/invoices/{invoice_id}` replaces corrected invoice fields and line items atomically.
- `POST /api/invoices/{invoice_id}/approve` validates core fields and marks the invoice `completed` and approved.
- `GET /api/invoices/{invoice_id}/document` serves the stored PDF or image preview.

Approved invoices cannot be changed or approved twice. Corrections remain in extraction metadata as `corrected_fields`. Approval requires invoice number, invoice date, supplier name, currency, and total. Saving corrections preserves `needs_review` status until explicit approval.

The React review page uses these backend endpoints for uploaded invoices while retaining local mock/demo behavior for sample records.

## Phase 9: Authentication and Authorization

FastAPI now provides JWT registration, login, logout guidance, and current-user endpoints:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `GET /api/auth/admin/users` for admin users

Passwords use bcrypt and JWT access tokens use the configured HS256 secret. Tokens expire after `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`. Every invoice, audit, document, correction, approval, and reprocessing endpoint derives ownership from the authenticated token principal. Cross-user resources return `404` to avoid revealing their existence.

Configure:

- `JWT_SECRET_KEY`: required production signing secret
- `JWT_ALGORITHM`: defaults to `HS256`
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`: defaults to `30`

The frontend stores the bearer token locally, protects application routes, sends Authorization headers on API requests, loads documents as authenticated blobs, and clears the token on logout.

## Phase 8: Production Readiness and Reliability

Phase 8 adds startup exception handlers, structured application logging, atomic correction transactions, audit history, approval timestamps, and upload corruption checks. The API preserves existing response shapes while returning consistent HTTP status codes for missing records, invalid states, database failures, and validation errors.

The `invoice_audit_events` table records invoice creation, extraction processing, field corrections, extraction failures, and approvals. Audit payloads contain field/status values only and do not store raw document text or API secrets.

Backend integration coverage includes upload, invalid and corrupted files, extraction, pagination/filtering, correction, approval, approved-record protection, audit history, document serving, missing records, and database transaction behavior.

## Environment

- `APP_ENV`: environment label, defaults to `development`.
- `DATABASE_URL`: SQLAlchemy URL using the `postgresql+psycopg` driver. Required for database connectivity.
- `FRONTEND_ORIGINS`: comma-separated allowed browser origins; defaults to `http://localhost:5173`.
- `EXTRACTION_PROVIDER`: extraction mode; use `openai-compatible` to enable the LLM layer.
- `EXTRACTION_API_KEY`: provider credential; keep it only in local environment configuration.
- `EXTRACTION_MODEL`: provider model identifier.
- `EXTRACTION_BASE_URL`: OpenAI-compatible API base URL.
- `EXTRACTION_TIMEOUT_SECONDS`: LLM HTTP timeout; defaults to `30`.
- `LOG_LEVEL`: application logging level; defaults to `INFO`.
- `JWT_SECRET_KEY`: required HS256 signing secret; never use a placeholder in production.
- `JWT_ALGORITHM`: JWT signing algorithm; defaults to `HS256`.
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`: access-token lifetime; defaults to `30`.