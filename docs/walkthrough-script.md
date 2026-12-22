# InvoiceIQ AI Engineer Assessment Walkthrough

**Target length:** 5–7 minutes

Use a synthetic or non-sensitive invoice document. The PDF path is the most reliable live walkthrough: the frontend browser validation currently accepts PDF, PNG, and JPG, while the backend also implements XLSX, XLS, CSV, and TIFF validation and extraction.

Do not show passwords, API keys, JWT tokens, database records, or real customer documents.

## 1. Introduction and architecture — 40 seconds

**What to click**

1. Open `http://127.0.0.1:5173/`.
2. If prompted for authentication, continue to the login screen. Once signed in, start on the **Dashboard**.

**Screen**

- Dashboard in the signed-in application shell.

**What to explain**

“InvoiceIQ is a full-stack invoice extraction and review workspace. The React frontend uses protected routes and calls a FastAPI backend. FastAPI authenticates users with JWT, owns the invoice and document records, and stores them in SQLAlchemy with SQLite locally. Uploaded content is processed by document parsing and optional LLM extraction, then exposed through Pydantic schemas for review, correction, approval, and audit history.”

**Successful behavior**

- The dashboard shell is visible with **Dashboard**, **Upload Invoice**, **Invoice Review**, and **Invoice History** navigation.
- Summary cards show total, completed, needs-review, and failed invoice counts for the signed-in user.

## 2. Login and authentication — 35 seconds

**What to click**

1. If signed out, open `http://127.0.0.1:5173/login`.
2. Enter a prepared demo account email and password.
3. Click **Sign in**.
4. Open the profile menu in the top-right corner and point to the displayed email and role.

**Screen**

- Login screen, then the protected dashboard.

**What to explain**

“Authentication uses email and password. The backend verifies bcrypt password hashes and issues an HS256 JWT. The frontend stores the access token in local storage, sends it as a bearer token, and redirects unauthenticated users to `/login`. Invoice list and detail operations are ownership-filtered, so a user receives only records associated with that account.”

**Successful behavior**

- Valid credentials return to the dashboard or the route the user originally attempted.
- Invalid credentials show an authentication error.
- The profile menu shows the account email and either **Workspace admin** or **Invoice reviewer**.
- Sign out clears the local session and redirects to `/login`.

## 3. Invoice upload — 50 seconds

**What to click**

1. Click **Upload Invoice** in the left navigation or **Upload invoice** on the dashboard.
2. Click **Browse files** or drag in a synthetic PDF, PNG, or JPG.
3. Confirm the selected filename and size.
4. Click **Create review record**.

**Screen**

- Upload Invoice page, then automatic navigation to Invoice Review for the uploaded invoice.

**What to explain**

“The upload route requires authentication and validates the filename, file signature, content type, size, and document structure. The current frontend file check is PDF, PNG, or JPG. The backend has additional format support for XLSX, XLS, CSV, and TIFF, but it is not necessary to claim that all of those can be reached through this frontend’s browser upload check. Files are stored under a UUID in the upload directory, and the uploaded record is associated with the signed-in user.”

**Successful behavior**

- The selected file appears with its filename and size.
- During processing, the **Preparing...** button and progress bar appear briefly.
- A `201` upload response creates a document and invoice record, then the review route opens automatically.
- Unsupported or oversized files show a visible error and are not created as review records.

## 4. Gemini-powered extraction — 45 seconds

**What to click**

1. Stay on the Invoice Review page after upload.
2. If the record is ready, point to the populated extracted fields.
3. Do not claim Gemini is active unless the selected record’s metadata or server configuration verifies it.

**Screen**

- Invoice Review with the document preview and extracted field form.

**What to explain**

“Extraction first converts the document into text: PDF text or raster OCR, workbook rows for spreadsheets, or OCR for supported image formats. The application can then merge local parsing with a configured LLM provider. The native Gemini provider calls Google’s `generateContent` API when Gemini is configured; an OpenAI-compatible provider is also implemented. The upload endpoint records provider use, provider errors, confidence, and extracted text in extraction metadata.”

**Successful behavior**

- Live configuration: the Gemini or compatible provider extracts fields and/or confidence metadata into the record.
- Local fallback or provider failure: the application may still return locally parsed or partially extracted fields and show the record as needs review or failed.
- The UI should show the actual status and fields, not a fabricated provider result.

**For a safe demonstration**

“On this machine, verify the provider from the current configuration or the returned extraction metadata immediately before recording. If no key or provider is available, say that the system falls back to the local workflow and demonstrate that behavior rather than claiming a live Gemini response.”

## 5. Extracted invoice information — 50 seconds

**What to click**

1. Scan the **Invoice details**, **Parties**, and **Financial details** sections.
2. Scroll to **Line items**.
3. Optionally click **View JSON** and briefly show the structured draft.

**Screen**

- Extracted invoice information form in the right side of Invoice Review.

**What to explain**

“The extraction contract contains invoice number and dates, supplier and customer information, currency, totals, payment terms, and line items. Missing values are marked **Missing**. Confidence values are shown when the metadata provides them; low-confidence values display as **Review**. Currency is validated as an ISO 4217 code, dates use `YYYY-MM-DD`, and monetary and quantity fields are constrained to non-negative values.”

**Successful behavior**

- Populated fields, missing-field warnings, confidence labels, line items, and status badge reflect the actual API record.
- The JSON dialog reflects the current draft and **Copy JSON** copies it to the clipboard.
- A successful API record remains owned by the current user and is listed by the dashboard and history page.

**Do not claim**

- Do not claim duplicate-invoice detection or invoice-arithmetic validation; these are not implemented.
- Do not claim real OCR accuracy from this application-wide verification without a labeled dataset.

## 6. Invoice review and manual correction — 45 seconds

**What to click**

1. Change one clearly visible field, such as supplier name or invoice number.
2. Observe the field’s **Edited** label and the edited count in the section heading.
3. Click **Save changes**.
4. Wait for **Changes saved.** in the toast.

**Screen**

- Invoice Review with the edited field and success toast.

**What to explain**

“The review page builds a draft from the extracted record and compares edits with the original extracted values. Saving sends the draft and corrected-field names to the backend through `PATCH /api/invoices/{invoice_id}`. The backend validates the payload, replaces the editable invoice fields and line items, sets the status to needs review, and records a corrected audit event.”

**Successful behavior**

- The changed field is marked **Edited**.
- **Changes saved.** appears.
- Refreshing or reopening the record should show the saved corrected value.
- Editing an already approved or completed invoice returns a conflict response instead of changing it.

## 7. Approval workflow — 40 seconds

**What to click**

1. Ensure invoice number, invoice date, supplier name, currency, and total are populated.
2. Click **Approve invoice**.

**Screen**

- Invoice Review, followed by the completed status badge and success toast.

**What to explain**

“Approval applies the current draft, then requires invoice number, invoice date, supplier name, currency, and total. If an approval field is missing, the API returns a `422` validation response. Once all required values are present, the backend sets status to completed and approved to true, records an approved timestamp and audit event, and prevents further editing.”

**Successful behavior**

- **Invoice approved.** appears.
- The status badge changes to completed.
- The backend blocks subsequent edits with an approved-invoice conflict.
- If a required field is missing, no approval occurs and the missing fields are reported.

**Do not**

- Do not approve real financial documents or explain away an API validation result during the recording.

## 8. Audit history and invoice history — 50 seconds

**What to click**

1. From the review screen, open **Invoice History** in the left navigation.
2. Search by invoice number or supplier, or change the status, date, or sort controls.
3. Open the approved or edited record from the table.
4. If available in the walkthrough environment, demonstrate the audit endpoint in Swagger with the invoice ID. Otherwise explain the audit API and backend event types without claiming that an audit panel exists in the UI.

**Screen**

- Invoice History table, then optional Swagger `/api/invoices/{invoice_id}/audit` endpoint.

**What to explain**

“The UI provides invoice-number and supplier search, status filtering, date filtering, and date or amount sorting over records loaded from the API. The backend stores invoice ownership and audit events such as created, processed, corrected, approved, and extraction failed. The audit endpoint is authenticated and ownership-protected. It is available in Swagger and not represented by a separate audit screen in the current React UI.”

**Successful behavior**

- The table filters and sorts the loaded records.
- A selected record opens in Invoice Review.
- Swagger returns an event list for an owned invoice, with event type, previous values, updated values, and timestamp.
- An unowned or unknown invoice is rejected rather than exposed.

## 9. Document preview and FastAPI Swagger — 45 seconds

**What to click**

1. On a PDF review record, use the PDF previous/next page buttons if the document has multiple pages.
2. Use **Zoom in** and **Zoom out**.
3. Open `http://127.0.0.1:8000/docs` in a separate tab.
4. In Swagger, show `/api/auth`, `/api/health`, and `/api/invoices` route groups.

**Screen**

- Invoice Review document preview, then FastAPI Swagger UI.

**What to explain**

“For PDF review, the backend renders the requested page to a PNG preview rather than embedding a PDF iframe. PNG and JPG previews use the original image bytes. TIFF has a backend preview conversion, while spreadsheet documents do not have an implemented image preview. The page controls and zoom operate on the frontend preview state.”

“In Swagger, authentication routes issue and inspect bearer sessions; invoice routes cover upload, list, detail, correction, approval, audit, reprocessing, original download, and preview. Protected endpoints require a bearer token.”

**Successful behavior**

- The preview loads the expected PDF page or image.
- Page controls change the preview within valid page bounds.
- Zoom changes visibly between 60% and 140%.
- Swagger loads the FastAPI route list and shows request/response schemas.

## 10. Limitations and conclusion — 30 seconds

**What to click**

1. Keep Swagger or the dashboard visible.
2. End on the dashboard or architecture documentation.

**Screen**

- FastAPI Swagger or InvoiceIQ Dashboard.

**What to explain**

“The implemented system has authenticated ownership, document upload and processing, Gemini/local extraction paths, structured review, corrections, approval, persisted audit events, and API documentation. Its current boundaries are clear: browser validation in this version exposes PDF, PNG, and JPG; spreadsheet, TIFF, and layout fidelity remain backend capabilities rather than a fully polished workflow; no duplicate or totals-arithmetic validation is implemented; search is frontend filtering over API records; processing is synchronous; and there is no frontend test runner or real labeled OCR/extraction benchmark.”

**Successful conclusion**

- Finish with a verified capability summary, not an aspirational feature claim.
- Mention that the backend test suite and frontend build/lint have been run, while real-world extraction quality still requires a labeled evaluation dataset and OCR benchmarks.

# Recording preparation checklist

- [ ] Start the FastAPI server at `http://127.0.0.1:8000` and confirm `http://127.0.0.1:8000/api/health` reports connected database status.
- [ ] Start the Vite frontend at `http://127.0.0.1:5173` and confirm login is reachable.
- [ ] Prepare one synthetic PDF that is easy to read and contains an invoice number, dates, supplier, currency, and total.
- [ ] Prepare a valid demo account and confirm its role is reviewer or admin.
- [ ] Confirm the account has no real or sensitive invoices before recording.
- [ ] Verify whether Gemini is configured and whether a live provider call succeeds.
- [ ] If Gemini is unavailable, prepare to demonstrate local extraction/fallback truthfully.
- [ ] Clear or organize the account’s invoice history so the demo record is easy to find.
- [ ] Verify login, logout, upload, save, approval, history filters, PDF preview, and Swagger before recording.
- [ ] Test approval with all required fields: invoice number, invoice date, supplier name, currency, and total.
- [ ] Confirm an intended correction visibly differs from the extracted value.
- [ ] Remove API keys, JWT tokens, passwords, and real customer data from the screen and browser profile.
- [ ] Set browser zoom and window size for a clear 16:9 recording.
- [ ] Record in a quiet tab context and close unrelated notifications, terminals, and secrets.
- [ ] Leave Swagger `/docs` open in a second tab for a clean route demonstration.
- [ ] Keep the walkthrough at approximately 5–7 minutes.
