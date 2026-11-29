# InvoiceIQ Database Schema

## Entity relationship diagram

```mermaid
erDiagram
    USERS ||--o{ INVOICES : owns
    DOCUMENTS ||--o| INVOICES : represented_by
    INVOICES ||--o{ INVOICE_LINE_ITEMS : contains
    INVOICES ||--o{ INVOICE_AUDIT_EVENTS : has
    INVOICES ||--o| INVOICE_EXTRACTION_METADATA : has

    USERS {
        varchar id PK
        varchar email UK
        varchar password_hash
        varchar role
        boolean is_active
        datetime created_at
    }

    DOCUMENTS {
        varchar id PK
        varchar original_filename
        varchar content_type
        integer size_bytes
        varchar storage_path
        varchar status
        datetime created_at
    }

    INVOICES {
        varchar id PK
        varchar status
        varchar invoice_number
        date invoice_date
        date due_date
        varchar supplier_name
        text supplier_address
        varchar supplier_email
        varchar customer_name
        text customer_address
        numeric subtotal
        numeric tax
        numeric discount
        numeric total
        varchar currency
        text payment_terms
        varchar source
        varchar user_id FK
        varchar document_id FK
        boolean approved
        datetime approved_at
        datetime created_at
        datetime updated_at
    }

    INVOICE_LINE_ITEMS {
        varchar id PK
        varchar invoice_id FK
        integer position
        varchar description
        numeric quantity
        numeric unit_price
        numeric tax_rate
        numeric amount
    }

    INVOICE_AUDIT_EVENTS {
        varchar id PK
        varchar invoice_id FK
        varchar event_type
        json previous_values
        json updated_values
        datetime created_at
    }

    INVOICE_EXTRACTION_METADATA {
        varchar invoice_id PK_FK
        json confidence
        json validation
        json corrected_fields
        datetime extracted_at
    }
