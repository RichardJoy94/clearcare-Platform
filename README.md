# ClearCare Platform MVP

Multi-tenant SaaS healthcare compliance & analytics platform built with **FastAPI** and **Next.js 14**, featuring **PostgreSQL Row-Level Security** (RLS), **Auth0** authentication, and **S3** file storage.

## 🏗️ Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  Next.js 14 │──────│  FastAPI API │──────│ PostgreSQL  │
│  Frontend   │      │   + Auth0    │      │  (RLS)      │
└─────────────┘      └──────────────┘      └─────────────┘
                           │
                           │
                     ┌─────┴──────┐
                     │   AWS S3   │
                     │  / MinIO   │
                     └────────────┘
```

### Key Features

- **Multi-Tenant Architecture**: Complete data isolation via PostgreSQL Row-Level Security
- **Secure Authentication**: Auth0 OIDC/JWT with custom tenant claims
- **File Storage**: S3-compatible storage with tenant-prefixed keys and encryption
- **Validation Service**: Healthcare data compliance validation (via `clearcare_compliance` library)
- **Analytics Dashboard**: KPI metrics and validation results visualization

## 📋 Prerequisites

- Docker & Docker Compose
- (Optional) Node.js 20+ for local frontend development
- (Optional) Python 3.11+ for local API development
- Auth0 account (free tier works)

## 🚀 Quick Start

### 1. Clone and Configure

```bash
# Clone the repository
cd "ClearCare Platform MVP"

# Copy environment template
cp .env.template .env

# Edit .env and fill in your Auth0 credentials
nano .env
```

### 2. Auth0 Setup

1. Create a new **Application** in Auth0 Dashboard:
   - Type: Regular Web Application
   - Allowed Callback URLs: `http://localhost:3000/api/auth/callback`
   - Allowed Logout URLs: `http://localhost:3000`
   - Allowed Web Origins: `http://localhost:3000`

2. Create an **API** in Auth0:
   - Identifier: `https://api.clearcare.io` (use this as `AUTH0_AUDIENCE`)
   - Enable RBAC

3. Add custom claims via **Actions** (Post-Login):
   ```javascript
   exports.onExecutePostLogin = async (event, api) => {
     const namespace = 'https://clearcare.io';
     api.idToken.setCustomClaim(`${namespace}/tenant_id`, event.user.user_metadata.tenant_id);
     api.accessToken.setCustomClaim(`${namespace}/tenant_id`, event.user.user_metadata.tenant_id);
     api.accessToken.setCustomClaim(`${namespace}/role`, event.user.user_metadata.role || 'member');
   };
   ```

### 3. Start Services

```bash
# Start all services
make up

# View logs
make logs

# Check health
make health
```

Services will be available at:
- **API**: http://localhost:8000 (OpenAPI docs at `/docs`)
- **Frontend**: http://localhost:3000
- **MinIO Console**: http://localhost:9001 (credentials: `minioadmin` / `minioadmin`)

### 4. Seed Sample Data

```bash
# Create a demo tenant and user
make seed
```

This creates:
- Tenant: `hospital-demo` 
- User: `admin@demo.hospital`

For local testing with the demo tenant, use the tenant ID printed by the seed script in the `X-Tenant-Id` header.

### 5. Dev Reset & Verify

Need a clean slate or to confirm tenant admin endpoints? Follow this three-step flow:

1. **Reset everything:**  
   ```bash
   make dev-reset
   ```
2. **Fetch a bearer token:** Sign in via the dashboard helper at `http://localhost:8000/auth-token-help` (see `GET_TOKEN.md` for alternatives) and copy the `Authorization: Bearer …` value.
3. **Run the smoke test:**  
   ```bash
   BEARER="Bearer <token>" make smoke
   ```

The smoke runner prints `/__debug/tenants/status`, lists tenants before/after creation, and exits non-zero on failure. When a real bearer isn't available you can omit `BEARER` and rely on `DEV_BYPASS_AUTH=true`, but exercising the smoke test with a real token is recommended.

See `docs/tenants-debugging.md` for deeper troubleshooting steps and manual diagnostics commands.

## 📁 Project Structure

```
.
├── api/                      # FastAPI Backend
│   ├── app/
│   │   ├── main.py           # FastAPI app with middleware
│   │   ├── core/             # Config, security, db, s3
│   │   ├── middleware/       # Tenant resolution
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic DTOs
│   │   └── routers/          # API endpoints
│   ├── alembic/              # Database migrations
│   ├── scripts/              # Seed, RLS scripts
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                 # Next.js 14 Frontend
│   ├── app/                  # App Router pages
│   │   ├── page.tsx          # Dashboard
│   │   ├── upload/           # Upload page
│   │   ├── runs/             # Runs listing & detail
│   │   └── (components)/     # Reusable components
│   ├── lib/api.ts            # API client with auth
│   ├── middleware.ts         # Tenant resolution
│   └── Dockerfile
│
├── infra/
│   └── db/init.sql           # Database roles & permissions
│
├── docker-compose.yml
├── Makefile
└── README.md
```

## 🔐 Security & RLS Implementation

### Row-Level Security (RLS)

All tenant-scoped tables have RLS enabled with `FORCE ROW LEVEL SECURITY`:

```sql
ALTER TABLE validations ENABLE ROW LEVEL SECURITY;
ALTER TABLE validations FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation ON validations
  USING (tenant_id = current_setting('app.tenant_id')::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
```

### Tenant Context Enforcement

Every database session sets the `app.tenant_id` GUC variable via SQLAlchemy event hook:

```python
@event.listens_for(AsyncSession, "after_begin")
def _set_tenant_guc(session, transaction, connection):
    tenant_id = session.info.get("tenant_id")
    if tenant_id:
        connection.execute(
            text("SET LOCAL app.tenant_id = :tid"),
            {"tid": str(tenant_id)}
        )
```

The tenant middleware extracts `tenant_id` from:
1. JWT custom claim (`https://clearcare.io/tenant_id`)
2. `X-Tenant-Id` header (dev mode only)
3. Host subdomain (e.g., `hospital-a.clearcare.io`)

### CORS & Upload Limits

Configured via environment variables:
- `CORS_ALLOWED_ORIGINS`: Comma-separated list of allowed origins
- `MAX_UPLOAD_SIZE_MB`: Maximum file size (default: 50MB)

### S3 Encryption

Files are encrypted at rest:
- **KMS encryption** if `AWS_KMS_KEY_ID` is set
- **AES256** otherwise

## 📊 Usage

### Upload & Validate

1. Navigate to http://localhost:3000
2. Sign in with Auth0
3. Go to **Upload** page
4. Drag and drop a file (CSV, JSON, XLSX)
5. View validation results on the **Runs** page

### API Usage (cURL)

```bash
# Health check
curl http://localhost:8000/healthz

# Upload file (with tenant header in dev mode)
curl -X POST http://localhost:8000/upload \
  -H "X-Tenant-Id: <tenant-id-from-seed>" \
  -F "file=@sample.csv"

# List runs
curl http://localhost:8000/runs \
  -H "X-Tenant-Id: <tenant-id-from-seed>"
```

## 🧪 Testing

```bash
# Run API tests
make test

# Manual testing with seed data
make seed
make shell-db   # Access database
```

## 🔄 CI/CD

### GitHub Actions

The project includes two automated workflows:

#### 1. CI (`ci.yml`)
- **Triggers**: On push/PR to `main` and `develop` branches
- **Backend**: Unit tests, Black formatting, Ruff linting
- **Frontend**: TypeScript type checking, ESLint, Next.js build

#### 2. Schema Watch (`schema-watch.yml`)
- **Triggers**: Nightly at 2 AM UTC + manual dispatch
- **Actions**:
  - Fetches latest CMS schemas from [CMSgov/hospital-price-transparency](https://github.com/CMSgov/hospital-price-transparency)
  - Updates `api/app/schemas/cms/` with new schemas and `version.json`
  - Bumps `SCHEMA_VERSION` in `api/app/core/config.py`
  - Opens PR if changes detected

### Schema Management

CMS schemas are automatically updated via `scripts/vendor_cms_schemas.py`:
- Fetches JSON schemas and CSV templates
- Calculates checksums for validation
- Maintains version tracking with commit hash and date

## 🚢 Deployment

### API (Render / Fly.io)

1. Push to Git repository
2. Create new **Web Service** in Render/Fly
3. Set environment variables from `.env.template`
4. Deploy (migrations run automatically via `Dockerfile` CMD)

### Frontend (Vercel)

1. Connect repository to Vercel
2. Set **Root Directory**: `frontend`
3. Add environment variables:
   - `AUTH0_SECRET`, `AUTH0_BASE_URL`, etc.
   - `NEXT_PUBLIC_API_BASE` → your API URL
4. Deploy

### Database (Managed PostgreSQL)

Use Render PostgreSQL, AWS RDS, or similar:
1. Create database
2. Run `infra/db/init.sql` manually (one-time)
3. Update both `DATABASE_URL` (runtime) and `DATABASE_URL_MIGRATIONS` (owner) in API environment

### S3 Storage

For production, use real AWS S3:
1. Create S3 bucket
2. Configure bucket policy for tenant-prefix access
3. Update `AWS_*` environment variables
4. Remove `AWS_ENDPOINT_URL` (or set to empty)

## 🛠️ Development

### Local API Development

```bash
cd api
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Local Frontend Development

```bash
cd frontend
npm install
npm run dev
```

## 📖 Appendix A: RLS + Tenant Context Hardening

### GUC Pattern

PostgreSQL's `current_setting('app.tenant_id')` allows per-session configuration. Setting this **immediately after session creation** ensures RLS policies have access to the tenant ID:

```python
# In api/app/core/db.py
async def get_db(tenant: TenantContext) -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        # Set RLS GUC immediately after session creation
        if tenant.tenant_id:
            await session.execute(
                text("SET LOCAL app.tenant_id = :tid"),
                {"tid": str(tenant.tenant_id)}
            )
        yield session
```

### Policy Enforcement

Policies use `USING` for SELECT and `WITH CHECK` for INSERT/UPDATE/DELETE:

```sql
CREATE POLICY tenant_isolation ON files
  USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
```

The `true` parameter in `current_setting()` prevents errors if the GUC is not set (returns `NULL` instead).

### FORCE RLS

`FORCE ROW LEVEL SECURITY` ensures RLS applies even to the table owner (superuser):

```sql
ALTER TABLE files FORCE ROW LEVEL SECURITY;
```

This prevents accidental tenant data leakage even in admin/migration scripts.

### Roles & Grants

Two roles are used:
- **`app_owner`**: Runs migrations, has table ownership
- **`app_role`**: Runtime queries, limited to CRUD operations

Grants:
```sql
GRANT USAGE ON SCHEMA public TO app_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_role;
```

### Dev Mode Bypass

In `DEBUG=true` mode, the API accepts `X-Tenant-Id` header to bypass Auth0:

```python
# In api/app/core/security.py
if settings.DEBUG and not credentials:
    tenant_id = request.headers.get("X-Tenant-Id")
    if tenant_id:
        return {"sub": "dev|user123", "https://clearcare.io/tenant_id": tenant_id}
```

**Never enable DEBUG in production.**

### Audit Logging

Key actions are logged to `audit_logs` table:
- File uploads
- Validation completions
- Tenant changes (admin)

Example:
```python
await audit_log(db, tenant_id, actor, "upload.created", resource_id)
```

### Indexes

Composite indexes optimize common queries:
```sql
CREATE INDEX idx_validations_tenant_created 
  ON validations (tenant_id, created_at DESC);
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `make test`
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues or questions:
- Open a GitHub issue
- Check Auth0 documentation: https://auth0.com/docs
- FastAPI docs: https://fastapi.tiangolo.com
- Next.js docs: https://nextjs.org/docs

---

Built with ❤️ for healthcare compliance

