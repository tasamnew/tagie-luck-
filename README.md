# TAGIE LUCK – Online Prize Platform (Full-Stack MVP)

TAGIE LUCK is a multi-product prize campaign platform built with **React + Tailwind** (frontend) and **Django + Django REST Framework** (backend). It supports campaign browsing, user accounts, sandbox/demo ticket purchases, a secure server-side random draw engine, winner publication, notifications, and an admin dashboard.

> **Important safety/compliance notice**
> - **Demo mode is ON by default.** No real money is charged and no real prizes are awarded in demo mode.
> - **Paid random prize campaigns must remain disabled until legal authorization is verified** and required payment/merchant approvals are in place.
> - Real Telebirr/CBE Birr processing is **not** activated by default. This repo provides documented integration points and sandbox flow only.
> - Never mark a ticket as confirmed based on an unverified screenshot/callback. The backend confirms tickets only after verified payment confirmation.

## What is included

### Backend (Django/DRF)
- Custom user model + profile + roles (`super_admin`, `campaign_manager`, `finance_admin`, `support_staff`).
- JWT auth (register/login/refresh/logout), password reset token flow (console email in dev), email verification token flow.
- Product catalog: categories, products, multiple images, specifications, retail value.
- Campaign management: statuses, rules, opening/closing dates, draw trigger (`sold_out` / `deadline` / `manual_review`), legal authorization link.
- Ticket system: unique ticket numbers, reserved/confirmed/cancelled/refunded states, per-user ticket history.
- Payment architecture:
  - Sandbox provider (demo) with server-side confirmation endpoint.
  - Manual admin verification endpoint (for authorized offline reconciliation).
  - Telebirr/CBE Birr config placeholders and server-to-server verification **integration points** (tickets are **not** confirmed without provider confirmation).
  - Idempotency key + unique transaction reference + duplicate prevention.
- Secure draw engine (`apps/draws/services.py`):
  - Locks campaign for draw.
  - Uses only **confirmed** tickets (excludes unpaid/refunded/cancelled).
  - Uses `secrets.SystemRandom` server-side selection.
  - Stores immutable draw record (winning ticket, timestamp, eligible count, snapshot hash, commit/reveal seed hash).
  - Publishes result separately (admin action).
  - Prevents duplicate winner record per campaign (OneToOne draw record).
- Notifications (in-app), support tickets, compliance authorization records, audit logs.
- Admin dashboard stats API + Django Admin.
- Demo seed command and `run_due_draws` management command.

### Frontend (React + Vite + Tailwind)
- Responsive modern UI with dark/light mode.
- Home page: featured campaigns, categories, how-it-works, winners, FAQ, trust/compliance messaging.
- Campaign listing with search/category filter.
- Campaign detail page: product details, progress bar, terms/eligibility, sandbox ticket purchase, published draw reveal animation (visual only).
- Winners page (privacy-safe public names).
- Auth pages: register/login.
- User pages: My Tickets, Profile/notification preferences.
- Admin dashboard: stats, campaign draw readiness/run/publish actions, recent payments, links to Django Admin/API docs.

## Project structure

```text
.
├── backend/
│   ├── config/                  # Django settings/urls/asgi/wsgi + media storage
│   ├── apps/
│   │   ├── accounts/            # User, profile, roles, auth
│   │   ├── products/            # Categories/products/images
│   │   ├── campaigns/           # Campaigns/rules/status history
│   │   ├── tickets/             # Ticket model + user/admin views
│   │   ├── payments/            # Payments/refunds + verification services
│   │   ├── draws/               # Draw engine + winner records
│   │   ├── notifications/       # In-app notifications
│   │   ├── support/             # Support tickets/messages
│   │   ├── compliance/          # Legal authorization records
│   │   └── auditlog/            # Audit logs + dashboard stats API
│   ├── common/                  # Shared permissions/pagination/base model
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/                 # Axios client
│   │   ├── context/             # Auth context
│   │   ├── pages/               # User + admin pages
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml
└── README.md
```

## Local setup (recommended)

### Prerequisites
- Python 3.11+ (3.12 recommended)
- Node.js 18+ (20 recommended)
- PostgreSQL 14+ (optional; SQLite works for local demo)

### 1) Backend setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Backend runs at: `http://127.0.0.1:8000`

- API root: `http://127.0.0.1:8000/api/`
- Swagger docs: `http://127.0.0.1:8000/api/docs/`
- Django admin: `http://127.0.0.1:8000/admin/`

### 2) Frontend setup

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at: `http://127.0.0.1:5173` (proxies `/api` to backend).

## Demo/test accounts (after `seed_demo`)

- Admin (staff/superuser): `admin` / `AdminPass123!`
- Demo users: `abel`, `sara`, `miki` / `DemoPass123!`

## Environment configuration

See `backend/.env.example`. Key settings:

- `DB_ENGINE=sqlite` (default) or `postgres`
- `DEMO_MODE=True` keeps the platform in safe demo mode.
- `PAYMENT_SANDBOX=True` enables sandbox verification path.
- `REQUIRE_LEGAL_AUTH_FOR_PAID_CAMPAIGNS=True` blocks enabling real paid campaigns without verified authorization.
- Telebirr/CBE Birr credentials are placeholders; keep disabled until approved.

## Media storage (Supabase + Render disk)

Uploaded images are **not** stored in the database. Django saves them through
`django-storages`, and the previous setup wrote them to `backend/media/` on
Render's **ephemeral** filesystem. Every deploy/restart deleted those files,
while the database kept the old rows, so the API returned image URLs that
answered `404` and the frontend fell back to `/images/image-unavailable.svg`.

This project now supports two backends and can use them together:

| Backend | Purpose |
| --- | --- |
| **Supabase Storage** (free tier) | Primary, durable object storage. Survives Render redeploys. |
| **Render persistent disk** | Local mirror/backup (`MEDIA_ROOT`, e.g. `/var/data/media`). |

`MEDIA_STORAGE_BACKEND` selects the mode:

| Value | Behaviour |
| --- | --- |
| `auto` (default) | Supabase when configured, otherwise local disk. |
| `supabase` | Supabase only. |
| `dual` | Supabase primary **and** Render disk mirror (both are written). |
| `local` | Local disk only (dev). |

Public URLs are built from `SUPABASE_PUBLIC_DOMAIN`, so files are served
directly from Supabase (no query-string signing) and are not proxied through
Render.

### 1) Supabase setup

1. Create a Supabase project (free tier is enough).
2. Go to **Storage → New bucket**, create a bucket named `media`, and mark it
   **Public** (the frontend loads images directly from it).
3. Go to **Project Settings → Storage → S3 connection** and copy:
   - S3 endpoint (for example `https://<ref>.supabase.co/storage/v1/s3`)
   - Region (for example `eu-west-2`)
   - Access key ID and secret access key
4. Set these environment variables (Render dashboard or `backend/.env`):

```env
MEDIA_STORAGE_BACKEND=supabase
SUPABASE_URL=https://<project-ref>.supabase.co
SUPABASE_S3_BUCKET=media
SUPABASE_S3_REGION=eu-west-2
SUPABASE_S3_ACCESS_KEY=...
SUPABASE_S3_SECRET_KEY=...
```

Optional overrides: `SUPABASE_S3_ENDPOINT`, `SUPABASE_PUBLIC_DOMAIN`,
`SUPABASE_STORAGE_PREFIX`.

### 2) Render setup (free tier friendly)

`backend/render.yaml` defaults to `MEDIA_STORAGE_BACKEND=supabase`, which needs
**no Render persistent disk** and works on the free web-service tier. Uploads
go straight to Supabase, so they survive redeploys.

If you later want a local mirror/backup on Render, switch to `dual` **and** add
a Render persistent disk (this requires a paid instance type):

```yaml
disk:
  name: tagie-media
  mountPath: /var/data
  sizeGB: 5

envVars:
  - key: MEDIA_STORAGE_BACKEND
    value: dual
  - key: MEDIA_ROOT
    value: /var/data/media
```

On the free tier, do not set `MEDIA_ROOT=/var/data/media` — that path is not
writable without a disk, and Supabase alone is sufficient.

### 3) Verify and repair

```powershell
cd backend
python manage.py check_media_storage   # write/read/public-fetch/delete probe
python manage.py audit_media           # list DB image rows whose files are missing
python manage.py sync_media --dry-run  # preview local -> Supabase backfill
python manage.py sync_media            # upload local mirror files missing in Supabase
```

`check_media_storage` fails with a clear message if the bucket is private or the
public domain is wrong. `audit_media` is the quickest way to find the images
that must be **re-uploaded** (the files deleted by earlier Render redeploys
cannot be recovered from the database alone). Re-upload them through Django
Admin or the admin dashboard.

> **Free-tier caveats:** Supabase pauses projects after roughly a week of
> inactivity (resume it from the dashboard; images stay unavailable until then,
> even with correct URLs). The free plan includes 1 GB of storage and 5 GB of
> egress per month. Render's free web instance sleeps when idle, but images keep
> working because the browser loads them directly from Supabase.

## PostgreSQL setup (optional)

1. Create DB/user in PostgreSQL.
2. Set in `backend/.env`:

```env
DB_ENGINE=postgres
DB_NAME=tagie_luck
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
```

3. Run migrations:

```powershell
python manage.py migrate
```

## Docker (dev)

```powershell
copy backend\.env.example backend\.env
docker compose up --build
```

Services:
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Postgres: `localhost:5432`

## Core API endpoints (summary)

Auth:
- `POST /api/auth/register/`
- `POST /api/auth/login/` (JWT)
- `POST /api/auth/token/refresh/`
- `POST /api/auth/logout/`
- `GET/PATCH /api/auth/me/`
- `POST /api/auth/password-reset/` / `confirm/`

Catalog/Campaigns:
- `GET /api/products/categories/`
- `GET /api/products/items/`
- `GET /api/campaigns/`
- `GET /api/campaigns/{slug}/`
- Admin CRUD via same campaign/product endpoints (staff)

Tickets/Payments:
- `POST /api/payments/initiate/` (auth)
- `POST /api/payments/{id}/sandbox-confirm/` (demo/sandbox only, owner)
- `POST /api/payments/{id}/manual-verify/` (admin)
- `GET /api/payments/mine/`
- `GET /api/payments/admin/`
- `GET /api/tickets/mine/`

Draws:
- `GET /api/draws/readiness/{campaign_id}/` (admin)
- `POST /api/draws/run/{campaign_id}/` (admin) — selects winner server-side
- `POST /api/draws/publish/{campaign_id}/` (admin)
- `GET /api/draws/public/winners/`
- `GET /api/draws/public/result/{campaign_id}/` (published only)

Admin/ops:
- `GET /api/admin/reports/dashboard/` (admin)
- `GET /api/admin/reports/audit-logs/` (admin)
- Django Admin: `/admin/`

## Secure draw design

The draw is implemented in `backend/apps/draws/services.py`.

1. Campaign is evaluated for readiness (status, trigger rule, legal authorization for real paid campaigns, no unresolved pending payments).
2. Campaign is locked (`closed`) inside a DB transaction.
3. Eligible tickets are loaded as **confirmed only**.
4. A snapshot hash (SHA-256 of ordered ticket numbers) is stored.
5. Winner is selected using `secrets.SystemRandom().choice(...)`.
6. A commit/reveal seed hash is stored (`public_seed_hash`) and reveal seed is stored for audit publication.
7. `DrawRecord` is created (immutable winning fields) and `Winner` record is created.
8. Campaign becomes `completed`. Public result is visible only after admin publishes.
9. Audit log entries are written.

**Important:** the frontend animation reveals a result that was already selected by the backend; it does not determine the winner.

## Payment integration notes (Ethiopia)

This project ships with a **sandbox/demo** payment flow and safe integration points:

- `apps/payments/services.py` contains the only ticket-confirmation path.
- For `telebirr`/`cbe_birr`, verification requires a real provider-confirmed payload/transaction ID (server-to-server). Do **not** trust client-side success screens.
- Before going live you must implement:
  - provider signature verification
  - server-to-server payment status query/confirmation
  - webhook/callback authentication
  - reconciliation jobs
  - refund workflow per provider rules
  - merchant credentials stored in secrets (never in code)

## Security & compliance controls implemented

- Password hashing (Django auth).
- JWT auth + refresh token blacklist on logout.
- RBAC roles + staff/superuser checks.
- CSRF/XSS/SQLi protections via Django/DRF defaults + secure settings.
- Rate limiting (DRF throttling).
- Input validation (serializers).
- Audit logging for key actions.
- Immutable draw record fields after creation.
- No plain-text password storage.
- Demo-mode guard and legal-authorization gate for paid campaigns.

## Tests

Run backend tests:

```powershell
cd backend
python manage.py test
```

Included tests cover:
- registration/login
- sandbox payment ticket confirmation
- duplicate/idempotent confirmation behavior
- draw selects confirmed tickets only
- draw record immutability

(You should expand tests before production: provider callback signature tests, concurrency/load tests, permissions matrix, and end-to-end UI tests.)

## Automated draw command

Run due draws (for cron/celery beat/Task Scheduler):

```powershell
cd backend
python manage.py run_due_draws
# dry run
python manage.py run_due_draws --dry-run
```

## Known limitations / next production steps

- Real Telebirr/CBE Birr server-to-server verification is an integration point (needs merchant credentials/contracts).
- SMS/email delivery uses console/dev settings by default; configure a real provider.
- Frontend admin is an operations dashboard; full CRUD is available via Django Admin/API (can be expanded into richer React admin screens).
- Add Celery/Redis worker for scheduled draws, notifications, and reconciliation.
- Add WebSocket push (Django Channels) for live progress/notifications (REST polling/refresh is currently used).
- Add PDF/CSV report exports and richer analytics charts.
- Add KYC/age verification workflow as required by local regulations.
- Perform legal review for Ethiopian lottery/prize-campaign compliance before any real-money launch.

## Legal disclaimer

This repository is a software implementation scaffold/MVP for an authorized prize platform. It does **not** grant legal permission to run paid prize draws. Operators are responsible for obtaining all required approvals, licenses, and payment-provider authorizations in Ethiopia.
