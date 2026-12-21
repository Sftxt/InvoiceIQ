# InvoiceIQ

InvoiceIQ is an AI-assisted invoice document-processing system built with React, FastAPI, SQLAlchemy, PyMuPDF, Pillow, Tesseract OCR, and an OpenAI-compatible/Gemini extraction provider.

## Business problem

Manual invoice review is repetitive and prone to missing or inconsistent fields. InvoiceIQ provides a review-oriented workflow: upload a document, extract structured data, compare extracted values, correct fields, approve the record, and retain audit history.

## Objectives

- Accept PDF, PNG, JPG, JPEG, TIFF, XLSX, XLS, and CSV invoice uploads.
- Extract invoice fields and line items through local parsing/OCR and optional Gemini or OpenAI-compatible LLM extraction.
- Validate dates, currencies, and non-negative monetary values.
- Allow authenticated reviewers to correct and approve invoices.
- Restrict invoice access to the owning user.
- Preserve audit events and extraction metadata.

## Key features

- JWT registration, login, logout, current-user lookup, and admin-only user listing.
- PDF, PNG, JPG, JPEG, TIFF, XLSX, XLS, and CSV upload validation and storage.
- Digital-PDF text extraction; image, TIFF, and scanned-PDF Tesseract OCR fallback.
- XLSX/XLS/CSV tabular text extraction across worksheets and rows.
- Gemini-native extraction and OpenAI-compatible provider support.
- Pydantic invoice, line-item, currency, date, confidence, and update validation.
- Invoice review, correction, approval, document preview, reprocessing, status filtering, and pagination.
- Audit events for creation, processing, correction, failure, and approval.
- Invoice history search and filtering in the React UI.

## Technology stack

| Area | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | FastAPI, Pydantic v2 |
| Database | SQLAlchemy 2, Alembic, SQLite for local development |
| Document processing | PyMuPDF, Pillow, Tesseract/Pytesseract, openpyxl, xlrd, xlwt test support |
| AI extraction | Google Gemini native API or OpenAI-compatible chat-completions API |
| Authentication | bcrypt, HS256 PyJWT access tokens |
| Testing | pytest, FastAPI TestClient, Vitest not configured |

## Architecture

The React application calls `/api` routes through Vite's development proxy. FastAPI authenticates requests, validates uploads and invoice updates, stores files and database records, runs local or LLM extraction, and exposes review/audit/document operations.

See [docs/architecture.md](docs/architecture.md) and [docs/database-schema.md](docs/database-schema.md).

## Prerequisites

- Windows PowerShell
- Python 3.11 or newer
- Node.js and npm
- Tesseract OCR for scanned PDFs and images
- Optional Gemini API key for LLM extraction

## Installation

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
npm install
```

## Environment configuration

Copy the backend template:

```powershell
Copy-Item backend\.env.example backend\.env
```

Minimum local configuration:

```dotenv
APP_ENV=development
DATABASE_URL=sqlite:///./invoiceiq.db
FRONTEND_ORIGINS=http://localhost:5173
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE_MB=10
EXTRACTION_PROVIDER=local
EXTRACTION_API_KEY=
EXTRACTION_MODEL=
EXTRACTION_BASE_URL=https://generativelanguage.googleapis.com/v1beta
EXTRACTION_TIMEOUT_SECONDS=180
LOG_LEVEL=INFO
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Do not commit `backend/.env`, API keys, JWT secrets, or database/upload data.

## Production setup

Use the root `.env.example` as a deployment template. Never commit `.env` or real credentials.

Required production values:

- `POSTGRES_PASSWORD`: strong PostgreSQL password.
- `JWT_SECRET_KEY`: random secret of at least 32 characters.
- `FRONTEND_ORIGINS`: exact HTTPS browser origin(s), comma-separated.
- `TRUSTED_HOSTS`: exact deployment host(s), comma-separated.
- `POSTGRES_DB` and `POSTGRES_USER`: database name and role.

Recommended PostgreSQL and application settings:

```dotenv
APP_ENV=production
LOG_LEVEL=INFO
MAX_UPLOAD_SIZE_MB=10
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20
DATABASE_POOL_RECYCLE_SECONDS=1800
VITE_API_BASE_URL=
EXTRACTION_API_KEY=
```

Set `VITE_API_BASE_URL` only when the frontend and API are hosted on different origins. For same-origin Docker deployment, leave it empty. When configuring a separate API origin, also add the exact frontend HTTPS origin to `FRONTEND_ORIGINS`.

## Supabase cloud configuration

Production PostgreSQL and private document storage are configured through environment variables:

```dotenv
APP_ENV=production
DATABASE_URL=postgresql://postgres.PROJECT_REF:PASSWORD@HOST:5432/postgres?sslmode=require
SUPABASE_URL=https://PROJECT_REF.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-supabase-service-role-key
SUPABASE_STORAGE_BUCKET=invoice-documents
JWT_SECRET_KEY=replace-with-a-long-random-secret
FRONTEND_ORIGINS=https://app.example.com
TRUSTED_HOSTS=api.example.com
MAX_UPLOAD_SIZE_MB=10
EXTRACTION_PROVIDER=gemini
EXTRACTION_API_KEY=your-gemini-api-key
EXTRACTION_MODEL=gemini-3.8-flash
```

Use the Supabase **Session Pooler** connection string for `DATABASE_URL`. InvoiceIQ normalizes PostgreSQL URLs to `postgresql+psycopg` and enables `sslmode=require` when it is absent. SQLite remains available for local development and tests.

Create a private `invoice-documents` bucket in Supabase Storage. The service role key is used only by the FastAPI backend. Never place it in `VITE_*` variables or browser code. Uploaded objects use UUID-based keys, and the backend streams private downloads through authenticated ownership checks.

For the Docker Compose migration service and backend, set `DATABASE_URL` to the Supabase pooler URL. The existing local PostgreSQL service remains available when `DATABASE_URL` is unset.

## Production startup with Docker

```powershell
Copy-Item .env.example .env
# Edit .env and set POSTGRES_PASSWORD and JWT_SECRET_KEY
docker compose config
docker compose up -d --build
```

The Compose stack starts PostgreSQL, runs Alembic migrations once, starts the FastAPI backend, and serves the React frontend through Nginx. PostgreSQL and uploaded documents are retained in Docker volumes. Check status and logs with:

```powershell
docker compose ps
docker compose logs -f postgres migrate backend frontend
```

## CI/CD status

GitHub Actions runs CI on pushes to `main` and on pull requests. The pipeline:

- installs and tests the FastAPI backend;
- upgrades a disposable SQLite database through every Alembic migration;
- runs the complete pytest suite;
- lints and builds the React/Vite frontend;
- validates `docker-compose.yml`; and
- builds both backend and frontend Docker images.

The workflow is in [.github/workflows/ci.yml](.github/workflows/ci.yml). It does not publish images or deploy to a hosting provider. Add deployment separately after selecting a cloud target and configuring credentials as GitHub Actions secrets or an OIDC identity.

## Database migrations

Docker migration command:

```powershell
docker compose run --rm migrate
```

For a manually hosted PostgreSQL database:

```powershell
cd backend
$env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE"
python -m alembic upgrade head
```

Migrations are additive and do not delete existing data. Always review and back up the database before a migration in production.

## Gemini configuration

Set:

```dotenv
EXTRACTION_PROVIDER=gemini
EXTRACTION_API_KEY=your-gemini-api-key
EXTRACTION_MODEL=gemini-3.8-flash
EXTRACTION_BASE_URL=https://generativelanguage.googleapis.com/v1beta
EXTRACTION_TIMEOUT_SECONDS=180
```

The native Gemini implementation posts to `/models/{model}:generateContent`. Model availability and account access vary; verify the configured model through Google AI Studio or the Gemini models endpoint.

## Database migrations

Run migrations from `backend`:

```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
```

Migration downgrade/upgrade verification:

```powershell
..\.venv\Scripts\python.exe -m alembic downgrade base
..\.venv\Scripts\python.exe -m alembic upgrade head
```

## Backend startup

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Health: `http://127.0.0.1:8000/api/health`  
OpenAPI: `http://127.0.0.1:8000/docs`

## Frontend startup

From the repository root:

```powershell
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to `http://127.0.0.1:8000`.

## API documentation

Primary route groups:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `GET /api/auth/admin/users`
- `GET /api/health`
- `POST /api/invoices/upload`
- `GET /api/invoices`
- `GET /api/invoices/{invoice_id}`
- `PATCH /api/invoices/{invoice_id}`
- `POST /api/invoices/{invoice_id}/approve`
- `GET /api/invoices/{invoice_id}/document`
- `GET /api/invoices/{invoice_id}/document/preview?page=1`
- `GET /api/invoices/{invoice_id}/audit`
- `POST /api/invoices/{invoice_id}/process`

All invoice and admin operations require an authenticated bearer token. Invoice lookups are owner-filtered. Approved records cannot be edited or approved twice.

## Authentication and authorization

- Registration creates a `reviewer` account.
- Passwords are stored as bcrypt hashes.
- API access uses HS256 JWT bearer tokens.
- The frontend stores the access token and restores `/auth/me` on reload.
- Promoting an account to `admin` requires updating the `users.role` database field.
- There is currently no frontend admin user-management screen.

## Supported document formats

| Format | Upload validation | Processing | Verified test coverage |
|---|---|---|---|
| PDF | Signature and PyMuPDF page validation | Digital text extraction; rasterization and Tesseract fallback | PDF upload and extraction tests |
| JPG/JPEG | Signature and Pillow verification | Pillow/Pytesseract image OCR | Upload validation tests; no OCR accuracy dataset |
| PNG | Signature and Pillow verification | Pillow/Pytesseract image OCR | Upload validation tests; no OCR accuracy dataset |
| TIFF | Pillow/TIFF signature and image verification | Multi-frame rasterization and Tesseract OCR | Synthetic multipage TIFF test; no OCR accuracy dataset |
| XLSX | ZIP signature and openpyxl workbook validation | Multi-worksheet openpyxl table/text extraction | Synthetic multi-sheet workbook test |
| XLS | OLE signature and xlrd workbook validation | Legacy xlrd worksheet extraction | Synthetic legacy workbook test |
| CSV | UTF-8, UTF-16, CP1252, or Latin-1 text decoding | CSV parsing and tabular text extraction | UTF-8/CP1252 synthetic tests |

Multiple-page PDFs are parsed by page text/OCR, but multi-page output quality is not independently evaluated.

## Testing

Backend:

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
```

Frontend:

```powershell
npm run build
npm run lint
```

A frontend test runner is not configured.

## Known limitations

- Search is currently browser-side against the loaded invoice list.
- Spreadsheet extraction uses a tabular-text fallback and does not yet provide a dedicated header/line-item schema detector for every layout.
- TIFF OCR quality depends on source resolution and Tesseract installation.
- Processing is synchronous; there is no background queue or real processing status endpoint.
- The upload progress UI is simulated.
- Advanced layout detection is not guaranteed for every spreadsheet, scanned invoice, or poor-quality TIFF.
- OCR quality depends on Tesseract installation and source-image quality.
- No server-side duplicate or invoice-arithmetic validation exists.
- The frontend has no dedicated admin user-management page.
- No labeled or production accuracy dataset is included.
- PostgreSQL migration compatibility is implemented, but local verification used SQLite.

## Future improvements

- Improve layout-specific spreadsheet header and line-item detection.
- Add duplicate and subtotal/tax/discount/line-total validation.
- Add server-side keyword and semantic search.
- Add background processing and durable processing status.
- Add frontend tests and OCR/evaluation datasets.
- Add architecture, database, and evaluation reports to automated CI.
- Replace local database/upload demo data with secure production storage.

## AI-assisted development disclosure

Google Gemini may assist invoice field extraction, but OCR/local parsing still runs first. Pydantic and approval rules validate or constrain extracted values. Human users perform corrections and final approval. GitHub Copilot and Pylance-assisted coding were used during development; implementation decisions and tests were manually run and verified.

Additional documents:

- [Architecture](docs/architecture.md)
- [Database schema](docs/database-schema.md)
- [Test report](docs/test-report.md)
- [Evaluation report](docs/evaluation-report.md)
- [Walkthrough script](docs/walkthrough-script.md)
- [AI disclosure](docs/ai-disclosure.md)

