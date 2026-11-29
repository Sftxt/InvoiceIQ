# Automated Test Report

## Test environment

- Operating system: Windows
- Backend: FastAPI, SQLAlchemy, Pydantic
- Database: SQLite for local test/runtime verification
- Python environment: repository `.venv`
- Frontend: React 19, TypeScript, Vite 8
- Report date: 2026-11-29

## Backend results

Command:

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
```

Result:

- Collected: 51
- Passed: 51
- Failed: 0
- Skipped: 0
- Warnings: 3

The suite also collected no hidden or external Gemini-dependent tests. Mock transport tests cover provider behavior; no live Gemini API accuracy test is included.

## Frontend results

```powershell
npm run build
npm run lint
```

- Production build: passed
- TypeScript and Vite build: passed
- Oxlint: passed with no reported findings
- Browser viewport preview: manually verified for the document panel
- Frontend unit/component test runner: not configured

## Phase 11 format test coverage

`backend/tests/test_format_support.py` covers:

- XLSX extraction across multiple worksheets
- Legacy XLS extraction
- CSV UTF-8 and CP1252 decoding
- Multipage TIFF OCR dispatch
- Empty/corrupted XLSX and XLS rejection
- Incorrect extension rejection
- Valid XLSX, XLS, CSV, and TIFF signatures

## API test coverage

Covered by `backend/tests/test_auth.py`, `test_health.py`, `test_document_upload.py`, and `test_invoice_review.py`:

- Registration and login
- `/auth/me`
- Invalid credentials and unauthorized requests
- Expired bearer tokens
- Admin-role authorization
- Cross-user invoice access prevention
- Health database status
- PDF and image upload validation
- Unsupported, empty, corrupted, and mismatched files
- Invoice listing, filtering, detail, correction, and approval
- Missing required approval fields
- Approved-record edit protection
- Missing invoice/document handling
- Document response serving
- Audit and model persistence

Not covered as automated tests:

- Live Gemini API availability or extraction quality
- Real Tesseract OCR accuracy
- Multiple-page PDF extraction quality
- Spreadsheet formats
- TIFF processing
- Semantic or server-side search
- Real PostgreSQL service behavior
- Frontend unit or browser automation tests

## Extraction test coverage

Covered:

- Common local invoice field parsing
- LLM success merging into parser fallback values
- LLM failure preserving fallback values
- Missing fields remaining null
- Malformed JSON rejection
- Invalid Pydantic response rejection
- 401 and 429 provider handling
- Provider timeout handling
- Native Gemini request formatting through mock transport
- Empty OCR text behavior

Not covered:

- A labeled production or synthetic ground-truth document accuracy benchmark
- Real scanned-document OCR quality
- Real Gemini extraction quality
- Multi-page PDF layouts
- Poor-quality scan preprocessing
- Spreadsheet extraction

## Validation test coverage

Covered:

- Invoice dates with strict ISO format
- Invalid dates
- Invalid ISO 4217 currency codes
- Negative monetary values
- Missing values as null
- Confidence score bounds
- Separate extraction metadata

Missing validation coverage:

- Duplicate-invoice detection
- Subtotal, tax, discount, line-total, and grand-total consistency
- Non-finite numeric values
- Cross-line-item arithmetic validation

## Security test coverage

Covered:

- Password hash omission from auth responses
- Bcrypt password verification
- JWT login and current-user behavior
- Expired-token rejection
- Role-based admin authorization
- Owner-filtered invoice access
- Cross-user resource denial
- Approved-record edit protection

Not covered:

- Refresh-token rotation
- Logout token revocation
- Rate limiting
- Upload malware scanning
- Prompt-injection document text defenses
- Secret scanning in Git history
- Production CORS and TLS configuration

## Warnings

- `starlette.testclient` emits a deprecation warning recommending `httpx2`.
- FastAPI emits `HTTP_422_UNPROCESSABLE_ENTITY` deprecation warnings in two telemetry paths.
- No test failures or lint findings were observed.

## Migration verification

Current/head revision:

```text
20261129_05
```

The migration heads and database current revision agree. PostgreSQL was not available for live verification; SQLite migration behavior was verified.
