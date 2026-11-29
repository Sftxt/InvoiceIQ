# Repository Preparation Report

## Repository inspection

- Source structure: React/Vite frontend and FastAPI/SQLAlchemy backend are present.
- Git executable: not available on the current PowerShell `PATH`; no Git status, remote, branch, or commit could be verified from this environment.
- Workspace `.git` metadata was not verified by the Git executable.

Git installation or VS Code Git integration is required before the repository can be initialized or pushed.

## Submission-sensitive cleanup

- `backend/.env` is ignored and has been sanitized of the exposed Gemini key and development JWT value.
- The Gemini API key must be revoked in Google AI Studio and replaced if reuse is required.
- `backend/.env.example` contains placeholder/empty values only.
- `backend/invoiceiq.db` and `backend/uploads/*` are ignored.
- Existing database and uploaded document data were not deleted.
- Temporary promotion scripts were removed.

## .gitignore verification

Ignored items include:

- `backend/.env`
- `backend/.venv/`
- `backend/invoiceiq.db`
- `backend/uploads/*`
- `node_modules/`
- `dist/`
- Python caches and test caches

Before committing, run secret and large-file scans and inspect `git status` output.

## Recommended Git commands

Install Git or add it to `PATH`, then run:

```powershell
cd "C:\Users\HP\portfolio\document extraction"
git init
git add .
git status
git diff --cached --stat
git commit -m "Prepare InvoiceIQ final assessment submission"
```

If the repository already has a remote:

```powershell
git remote -v
git branch -M main
git push -u origin main
```

If no remote exists, create an empty GitHub repository and add it:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git branch -M main
git push -u origin main
```

Do not use `git add -f` to force `.env`, SQLite database, uploads, virtual environments, or build output into the repository.

## Pre-push verification

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
cd ..
npm run build
npm run lint
```

Also verify:

```powershell
git status --ignored
```

No API key, JWT secret, password, real invoice data, uploaded document, SQLite database, or virtual-environment directory should appear in normal or forced staging.
