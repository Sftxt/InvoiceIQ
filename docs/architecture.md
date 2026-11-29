# InvoiceIQ Architecture

## Runtime overview

```mermaid
flowchart LR
    U[User browser] --> F[React 19 frontend]
    F -->|Bearer JWT| A[FastAPI application]

    A --> Auth[JWT authentication and RBAC]
    Auth --> Users[(users table)]

    A --> Upload[Upload validation and storage]
    Upload --> Files[Generated UUID files]
    Upload --> Documents[(documents table)]

    Upload --> Extract[Extraction orchestration]
    Extract --> PDF[PyMuPDF digital text]
    Extract --> OCR[Pillow and Tesseract OCR]
    Extract --> Local[Local regex and Pydantic parsing]
    Extract --> Gemini[Gemini or OpenAI-compatible provider]

    Local --> Validate[Pydantic and approval validation]
    Gemini --> Validate
    PDF --> Validate
    OCR --> Validate

    Validate --> DB[(SQLAlchemy database)]
    DB --> Invoices[(invoices)]
    DB --> Items[(invoice_line_items)]
    DB --> Metadata[(invoice_extraction_metadata)]
    DB --> Audit[(invoice_audit_events)]

    A --> Review[Correction and approval API]
    Review --> Audit
    Review --> Invoices

    F -->|Invoice and document APIs| A
```

## Components

### Frontend

- React 19, TypeScript, and Vite.
- Protected routes for dashboard, upload, review, and history.
- Login and registration use `/api/auth`.
- The invoice provider loads API records after authentication and supports correction and approval calls.
- History search, status, date filtering, and sorting are implemented in the browser over the loaded invoice list.
- The dashboard and invoice history contain both API records and sample/demo records in some frontend state paths.

### Backend API

- FastAPI exposes `/api/auth`, `/api/health`, and `/api/invoices` routers.
- SQLAlchemy sessions are created per database request.
- Exceptions are handled consistently by custom FastAPI handlers.
- Invoice lookups are owner-filtered for all relevant routes.

### Authentication

- Registration hashes passwords with bcrypt.
- Login verifies bcrypt and issues an HS256 JWT access token.
- Protected routes require a bearer token.
- `/api/auth/admin/users` requires the `admin` role.
- Newly registered users receive `reviewer` role in the backend.

### Upload and file storage

- Supported uploads are PDF, PNG, JPG, and JPEG.
- Size, filename suffix, declared content type, signature, PDF page count, and image integrity are validated.
- Stored filenames use UUID prefixes.
- The default local storage directory is `backend/uploads`.

### Document extraction

1. Digital PDF pages are read through PyMuPDF text extraction.
2. If PDF text is empty, PDF pages are rasterized and processed by Tesseract.
3. PNG/JPG/JPEG files are processed by Pillow plus Tesseract.
4. Local regex/label parsing creates conservative fallback values.
5. A configured Gemini native provider or OpenAI-compatible provider may replace supported non-null fields.
6. Pydantic validates dates, ISO 4217 currencies, and non-negative amounts.

### Spreadsheet parsing

Spreadsheet parsing is implemented with openpyxl for XLSX, xlrd for legacy XLS, and Python csv text decoding for CSV. XLSX worksheets are combined across sheets and tabular rows are serialized into invoice text for the existing parser. Dedicated layout-aware spreadsheet schema detection is still limited.

### Persistence and audit

- SQLAlchemy models persist document metadata, user ownership, invoice fields, line items, extraction metadata, and audit events.
- Corrections replace structured values atomically and append a corrected audit event.
- Approval requires invoice number, invoice date, supplier name, currency, and total.
- Approved records cannot be changed or approved twice.

## Processing sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React frontend
    participant API as FastAPI
    participant Store as File and SQL database
    participant Parser as OCR/local parser
    participant AI as Gemini or compatible LLM

    User->>UI: Select invoice and submit
    UI->>API: POST multipart upload with JWT
    API->>Store: Validate, save file, create document/invoice
    API->>Parser: Extract PDF text or OCR image
    Parser-->>API: Structured fallback values and raw text
    alt Provider configured
        API->>AI: Send raw invoice text with extraction prompt
        AI-->>API: JSON response
        API->>API: Pydantic validation
    end
    API->>Store: Save invoice, line items, metadata, audit event
    API-->>UI: Invoice ID and processing result
    UI-->>User: Open review workflow

    User->>UI: Correct fields and save/approve
    UI->>API: PATCH or approval request
    API->>Store: Atomic correction and audit update
    API-->>UI: Updated invoice status
```
