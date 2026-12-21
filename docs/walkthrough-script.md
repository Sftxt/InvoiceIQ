INVOICEIQ AI-POWERED DOCUMENT INTELLIGENCE SYSTEM Written Application
Walkthrough for the Interviewer

Submission note This document is provided as a written walkthrough in 
place of a recorded video demonstration. It explains the implemented
application, its main workflows, the technology choices, and the
limitations that remain. The descriptions below should be read alongside
the source code and the application’s actual behavior. Features
identified as incomplete are not presented as completed.

1.  PROJECT OVERVIEW

InvoiceIQ is an invoice review application built with a React frontend
and a FastAPI backend. Its purpose is to help users upload invoice
documents, extract structured invoice information, review the extracted
values, correct fields when necessary, and approve invoices through a
controlled workflow.

The system combines conventional document-processing techniques with
optional large-language-model extraction. It is designed around a
human-review process: extracted information is not treated as
automatically correct simply because an AI provider returned it. Users
can inspect the result and make corrections before approval.

The main technologies reported in the project include: - React for the
user interface. - FastAPI for the backend REST API. - Python and
Pydantic for application logic and structured data validation. -
SQLAlchemy for database persistence. - Alembic for database schema
migrations. - JWT-based authentication and role-based access. - A local
extraction path and an optional Gemini integration for AI-assisted
extraction. - PDF and image processing components for supported uploaded
documents.

2.  HIGH-LEVEL SYSTEM ARCHITECTURE

The application follows a frontend/backend architecture.

The React frontend provides the screens used for authentication, invoice
upload, invoice history, invoice review, corrections, and approval. It
communicates with the backend through HTTP API requests.

The FastAPI backend exposes the application’s REST endpoints. It is
responsible for authenticating users, checking authorization and invoice
ownership, validating uploads, coordinating extraction, validating
structured invoice data, persisting records, and recording audit events.

SQLAlchemy provides the application’s database access layer, while
Alembic manages schema changes through migrations. Uploaded documents
are stored by the backend, and invoice records are associated with their
owning user.

The extraction workflow can use local document parsing and OCR-related
processing. When configured, the Gemini provider can receive extracted
document text and return structured invoice information. The provider is
optional: if it is not configured, the application can use its local
extraction path instead.

The overall flow is:

User -> React frontend -> FastAPI API -> Authentication and
authorization -> Upload validation and document storage -> Local
parsing/OCR and optional Gemini extraction -> Pydantic schema validation
-> SQLAlchemy persistence -> Invoice review and correction -> Approval
and audit history

3.  AUTHENTICATION AND ACCESS CONTROL

The application includes user registration, login, logout, and a
current-user endpoint. Passwords are hashed rather than stored as plain
text. The backend issues JWT access tokens and uses them to protect
invoice-related operations.

Two roles are implemented: - Reviewer - Admin

The backend applies authorization checks to protected operations.
Invoice ownership is derived from the authenticated user rather than
trusting a user identifier supplied by the client. Access to another
user’s invoice resources is restricted.

The frontend includes login and registration screens, protected
application routes, authenticated API requests, and a logout action.

Security limitations should also be understood. The implemented logout
behavior removes the token on the client; it does not provide
server-side token revocation or a token blacklist. Refresh-token
rotation, password reset, and email verification are not described as
implemented features. Browser token storage also has security trade-offs
and should be considered in a production hardening review.

4.  DOCUMENT UPLOAD

A user signs in and opens the invoice upload interface. The user selects
a supported document and submits it to the backend.

The backend checks the upload before accepting it. The implemented
upload protections include file-size limits, safe filename handling,
file-content checks, and rejection of invalid or corrupted PDF/image
uploads. Uploaded files are stored using safe generated filenames rather
than relying on a user-provided path.

The currently demonstrated upload formats are PDF, PNG, JPG, and JPEG.
The project has identified XLSX, XLS, CSV, and TIFF support as remaining
work. Those formats should not be considered supported until their
processing pipelines have been implemented and tested.

The upload workflow creates an invoice record that can be opened in the
review interface. The processing and extraction result is then available
for inspection.

5.  AI-ASSISTED INVOICE EXTRACTION

InvoiceIQ supports a local extraction provider and an optional Gemini
provider. The configured provider is controlled through environment
settings.

For the Gemini path, the application extracts document text and sends
the relevant text to Google’s Gemini API using its generateContent
integration. Gemini is used to identify invoice information and return
structured data for the application.

The intended invoice fields include: - Invoice number. - Invoice date
and due date, where available. - Supplier information. - Customer
information. - Currency. - Subtotal. - Tax. - Total. - Line items.

The project has previously been tested with a synthetic demo invoice,
and the user confirmed that Gemini successfully extracted invoice
information from it. This demonstrates a working integration for that
test case; it should not be interpreted as a measured accuracy result
across a representative dataset.

If Gemini is not configured or unavailable, the local extraction path
may be used. The application should not describe an extraction as
Gemini-powered unless the selected record’s provider metadata or
execution logs confirm that Gemini was actually used.

6.  STRUCTURED DATA AND VALIDATION

The backend uses Pydantic schemas to validate the structure and types of
invoice data. The implementation includes validation for invoice and
line-item fields, currency codes, dates, and monetary values. Confidence
and validation metadata are represented separately from the extracted
values.

The purpose of this layer is to prevent malformed extraction output from
being accepted as valid application data. It also provides a consistent
structure for the frontend review workflow.

A distinction is important: schema validation is not the same as
complete accounting verification. The currently identified gaps include
comprehensive duplicate-invoice detection and arithmetic reconciliation
across line items, subtotal, discounts, tax, and total. These should be
treated as outstanding improvements rather than completed capabilities.

7.  INVOICE REVIEW AND MANUAL CORRECTION

After extraction, a reviewer opens the invoice review screen. The
interface presents the stored invoice fields and the document preview
where available.

The reviewer can inspect the extracted values and correct editable
fields. The frontend sends the correction to the backend, and the
backend validates and persists the change. The implementation also
records correction events in the audit history.

The application includes protections for approved invoices. Approved
records are protected from subsequent editing through the relevant
backend workflow.

This human-in-the-loop design is important because OCR and LLM
extraction can make mistakes. The reviewer remains responsible for
checking the values against the source document before approval.

8.  APPROVAL WORKFLOW

The application provides an invoice approval action. Before approval,
the backend checks required core fields. The required fields reported
for this workflow are: - Invoice number. - Invoice date. - Supplier
name. - Currency. - Total.

When approval succeeds, the invoice’s approval status and timestamp are
stored. The application prevents ordinary editing of an approved invoice
through its protected workflow.

Approval should be demonstrated only with synthetic or otherwise
approved demonstration data. The application should not be used to
approve real customer financial documents during a public demonstration.

9.  DOCUMENT PREVIEW

The application provides a document preview endpoint and a frontend
preview experience for uploaded documents. The reported implementation
rasterizes uploaded PDFs into PNG images on the backend to support
previewing.

The preview can be used alongside the extracted fields so that a
reviewer can compare the structured information with the original
document. Page navigation and zoom controls should be demonstrated only
if they are available and working in the current frontend build.

10. AUDIT HISTORY

The backend records audit events for important invoice operations. The
reported event types include invoice creation, processing, corrections,
approval, and extraction failure.

An audit endpoint is available for retrieving the events associated with
an invoice. The audit history supports traceability by showing important
actions performed during the invoice lifecycle.

If the current frontend does not provide a dedicated audit-history
screen, the audit endpoint can be shown through the API documentation or
an authenticated API request. The existence of an API endpoint should
not be described as a dedicated frontend screen.

11. INVOICE HISTORY AND SEARCH

The frontend provides an invoice history view for inspecting previously
created invoice records. The reported implementation supports loading
invoice records from the backend and presenting them in the user
interface.

An important current limitation is that the previously identified search
behavior is performed in the React application over records already
loaded from the API. A dedicated server-side keyword-search endpoint and
semantic search are not yet verified as implemented.

Consequently, the application should not be described as having scalable
server-side or semantic search until those capabilities have been
implemented and tested.

12. BACKEND API

The FastAPI backend exposes endpoints for authentication and invoice
operations. The API documentation is available through Swagger UI at the
backend’s configured /docs route.

The implemented API areas include: - User registration and login. -
Logout and current-user information. - Admin-only user listing. -
Authenticated invoice upload and processing. - Invoice listing and
invoice details. - Document retrieval. - Invoice corrections. - Invoice
approval. - Invoice audit history.

The exact route paths and request schemas should be checked in the
current Swagger documentation and source code. This written overview
intentionally avoids guessing endpoint paths that may differ by project
configuration.

13. DATABASE AND PERSISTENCE

The backend uses SQLAlchemy models and Alembic migrations. The database
stores user and invoice information, invoice line items, processing and
validation metadata, and audit events.

The authentication implementation added a users table and an ownership
relationship between users and invoices. The audit implementation added
an audit-events table and approval timestamp information.

SQLite has been used for the reported development and automated
migration verification. Live PostgreSQL verification was identified as
outstanding in the project gap review. PostgreSQL compatibility in
configuration should not be confused with a successful test against a
running PostgreSQL server.

14. TESTING AND VERIFICATION

The project has been developed in phases with backend automated tests
and frontend build/lint checks.

The previously supplied walkthrough notes report: - 43 backend tests
passed. - Frontend production build passed. - Frontend lint passed. - No
frontend automated test runner was configured at that point. - No
labeled real-document accuracy dataset or real OCR quality benchmark had
been completed. - Live PostgreSQL verification had not been completed.

These are reported results from the development notes and should be
rerun against the final submitted commit before submission. The final
README and test report should record the exact commands, date,
environment, and actual results from that final run.

Unit tests that use mocked extraction responses do not measure real
Gemini extraction accuracy. A real evaluation requires documents with
manually verified ground-truth fields and actual runs through the
configured extraction pipeline.

15. CURRENT LIMITATIONS AND FUTURE IMPROVEMENTS

The following gaps were identified in the project review and should
remain visible to the evaluator until they are addressed and verified:

-   XLSX, XLS, CSV, and TIFF processing pipelines.
-   Server-side keyword search and semantic search.
-   A real background-processing queue for expensive OCR and AI
    operations.
-   Comprehensive duplicate-invoice detection.
-   Financial arithmetic reconciliation across line items, subtotal,
    tax, discounts, and total.
-   A frontend automated test runner and test suite.
-   A labeled real-document evaluation dataset and measured accuracy
    report.
-   A frontend admin user-management page.
-   Live PostgreSQL verification.

The project also has authentication hardening opportunities, including
server-side token revocation, refresh-token rotation, password reset,
email verification, and stronger browser token protections.

These limitations are stated to distinguish the implemented
functionality from planned work and to provide a clear basis for future
development.

16. AI-ASSISTED DEVELOPMENT DISCLOSURE

AI coding assistants were used to support parts of the development
process, including implementation guidance, code generation, debugging,
and documentation preparation. The project should be reviewed and tested
by the developer, and the final submission should disclose the extent of
AI assistance accurately.

The Gemini API is an application integration used for invoice
extraction. This is separate from the use of AI coding assistants during
software development.

17. CONCLUSION

InvoiceIQ demonstrates an end-to-end foundation for AI-assisted invoice
review. It brings together a React interface, FastAPI services, JWT
authentication, document upload, local and optional Gemini extraction,
structured validation, database persistence, manual correction,
approval, and audit history.

The system is designed to keep a human reviewer involved before invoice
approval. Its current capabilities and limitations are documented so
that the evaluator can distinguish verified functionality from
outstanding improvements.

This written walkthrough is submitted as an alternative to a recorded
video demonstration. It describes the system and its intended
demonstration flow, but it is not a substitute for independently
verifying the application’s behavior against the submitted source code.
