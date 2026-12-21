# InvoiceIQ Deployment

## Architecture

- React/Vite frontend served by Nginx or a static hosting platform.
- FastAPI backend on a cloud application platform or container host.
- Supabase PostgreSQL through the Session Pooler for application data.
- Private Supabase Storage bucket `invoice-documents` for uploaded documents.
- Alembic migrations run before application startup.

Local development continues to use SQLite and filesystem uploads. Production uses PostgreSQL and Supabase Storage.

## Supabase PostgreSQL

Copy the Session Pooler connection string from Supabase and set it as `DATABASE_URL`.

Supported URL forms include `postgresql://`, `postgres://`, and `postgresql+psycopg://`. InvoiceIQ normalizes these to the psycopg SQLAlchemy driver and requires SSL.

Run migrations after configuring the URL:

```powershell
cd backend
$env:DATABASE_URL="postgresql://..."
python -m alembic upgrade head
```

No migration currently changes document metadata. `storage_path` accepts both local paths and private `supabase://bucket/object-key` references.

## Supabase Storage

Create a private bucket named `invoice-documents`.

Set:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `SUPABASE_STORAGE_BUCKET=invoice-documents`

The backend uploads objects with UUID names and preserves the original filename in the `documents` table. The frontend never receives the service role key or permanent public URLs.

## Environment variables

Required in production:

| Variable | Purpose |
|---|---|
| `APP_ENV` | Must be `production` |
| `DATABASE_URL` | Supabase Session Pooler PostgreSQL URL |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend-only Supabase service role key |
| `SUPABASE_STORAGE_BUCKET` | Private bucket name |
| `JWT_SECRET_KEY` | Strong random access-token signing secret |
| `FRONTEND_ORIGINS` | Exact comma-separated browser origins |
| `TRUSTED_HOSTS` | Exact comma-separated API hosts |

Other supported variables include `MAX_UPLOAD_SIZE_MB`, extraction-provider settings, JWT lifetime, database pool settings, logging, and `VITE_API_BASE_URL`.

## Docker

Set environment variables in a deployment `.env` file and validate the stack:

```powershell
docker compose config
docker compose up -d --build
```

To use Supabase PostgreSQL and Storage with the container, set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_STORAGE_BUCKET`.

## Security

- Keep Storage private.
- Never expose the Supabase service role key through Vite or browser code.
- Never return public object URLs for documents.
- Retain ownership checks on every document download and preview.
- Use HTTPS and exact CORS/trusted-host values.
