# ClearCare Platform - Deployment Guide

This guide covers deploying the ClearCare Platform to production environments.

## Architecture Overview

```
┌──────────────┐         ┌──────────────┐         ┌─────────────┐
│   Vercel     │────────▶│    Render    │────────▶│  Postgres   │
│  (Frontend)  │         │     (API)    │         │   (RLS)     │
└──────────────┘         └──────────────┘         └─────────────┘
                                │
                                ▼
                         ┌─────────────┐
                         │   AWS S3    │
                         └─────────────┘
```

## Prerequisites

- [ ] Auth0 account with production tenant
- [ ] Vercel account (free tier works)
- [ ] Render account or similar (Fly.io, Railway, etc.)
- [ ] AWS account for S3
- [ ] Managed PostgreSQL (Render, AWS RDS, etc.)

## Step 1: Database Setup

### Database Connection Strategy

The platform uses **two separate database connections** for security:

- **`DATABASE_URL`**: Runtime connection using `app_role` (limited permissions)
- **`DATABASE_URL_MIGRATIONS`**: Migration connection using `app_owner` (full permissions)

This separation ensures:
- ✅ Runtime API has minimal database privileges (principle of least privilege)
- ✅ Migrations can create/modify schema (requires elevated permissions)
- ✅ Production security best practices
- ✅ Clear separation of concerns

### Option A: Render PostgreSQL

1. Create new PostgreSQL database in Render
2. Note the connection string (Internal Database URL)
3. Connect via psql:
   ```bash
   psql <DATABASE_URL>
   ```
4. Run initialization script:
   ```sql
   \i infra/db/init.sql
   ```
5. Create roles and grants as specified in `init.sql`

#### Role Permissions

The `infra/db/init.sql` script creates two roles:

**`app_owner` (Migration Role)**:
- `SUPERUSER` privileges (dev only - adjust for production)
- `CREATE` on schema `public`
- Owns all tables and sequences created by migrations
- Used by Alembic for schema changes

**`app_role` (Runtime Role)**:
- `USAGE` on schema `public`
- `SELECT, INSERT, UPDATE, DELETE` on all tables
- `USAGE, SELECT` on all sequences
- **No** `CREATE` privileges
- Used by FastAPI for runtime operations

### Option B: AWS RDS

1. Create PostgreSQL 15+ instance
2. Configure security groups (allow API server)
3. Create database: `clearcare`
4. Run `infra/db/init.sql`
5. Note connection string

## Step 2: S3 Bucket Setup

1. Create S3 bucket: `clearcare-prod-uploads`
2. Enable versioning
3. Enable server-side encryption (AES256 or KMS)
4. Create IAM user with policy:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "s3:PutObject",
           "s3:GetObject",
           "s3:DeleteObject",
           "s3:ListBucket"
         ],
         "Resource": [
           "arn:aws:s3:::clearcare-prod-uploads",
           "arn:aws:s3:::clearcare-prod-uploads/*"
         ]
       }
     ]
   }
   ```
5. Note Access Key ID and Secret Access Key

## Step 3: Auth0 Configuration

### Create Production Application

1. Go to Auth0 Dashboard → Applications
2. Create new **Regular Web Application**
3. Settings:
   - **Name**: ClearCare Production
   - **Allowed Callback URLs**: `https://your-app.vercel.app/api/auth/callback`
   - **Allowed Logout URLs**: `https://your-app.vercel.app`
   - **Allowed Web Origins**: `https://your-app.vercel.app`
4. Note **Client ID** and **Client Secret**

### Create API

1. Go to Auth0 Dashboard → APIs
2. Create new API:
   - **Name**: ClearCare API
   - **Identifier**: `https://api.clearcare.io`
   - Enable RBAC
3. Note **Identifier** (use as `AUTH0_AUDIENCE`)

### Add Custom Claims Action

1. Go to Actions → Flows → Login
2. Create new Action:
   ```javascript
   exports.onExecutePostLogin = async (event, api) => {
     const namespace = 'https://clearcare.io';
     
     // Get tenant_id from user metadata
     const tenantId = event.user.user_metadata?.tenant_id;
     if (tenantId) {
       api.idToken.setCustomClaim(`${namespace}/tenant_id`, tenantId);
       api.accessToken.setCustomClaim(`${namespace}/tenant_id`, tenantId);
     }
     
     // Get role from user metadata or default to member
     const role = event.user.user_metadata?.role || 'member';
     api.accessToken.setCustomClaim(`${namespace}/role`, role);
   };
   ```
3. Deploy and add to Login flow

## Step 4: Deploy API (Render)

### Create Web Service

1. Go to Render Dashboard → New → Web Service
2. Connect your Git repository
3. Settings:
   - **Name**: clearcare-api
   - **Root Directory**: `api`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type**: Starter (or higher)

### Environment Variables

Add the following environment variables in Render:

```bash
# Application
DEBUG=false
SECRET_KEY=<generate-with-openssl-rand-hex-32>
SCHEMA_VERSION=initial

# Database (from Render PostgreSQL or RDS)
DATABASE_URL=postgresql+psycopg://app_role:password@host:5432/clearcare
DATABASE_URL_MIGRATIONS=postgresql+psycopg://app_owner:password@host:5432/clearcare
DB_APP_ROLE=app_role
DB_OWNER_ROLE=app_owner

# Auth0
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_AUDIENCE=https://api.clearcare.io
AUTH0_ALGORITHMS=RS256
AUTH0_ISSUER=https://your-tenant.auth0.com/
AUTH0_ISSUER_BASE_URL=https://your-tenant.auth0.com/
DEV_BYPASS_AUTH=false

# Storage Provider (MINIO for dev, AWS for prod)
S3_PROVIDER=AWS

# AWS S3 (when S3_PROVIDER=AWS)
AWS_ACCESS_KEY_ID=<your-access-key>
AWS_SECRET_ACCESS_KEY=<your-secret-key>
AWS_DEFAULT_REGION=us-east-1
S3_BUCKET=clearcare-prod-uploads
AWS_KMS_KEY_ID=<optional-kms-key>

# MinIO (when S3_PROVIDER=MINIO) - for development only
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=clearcare-uploads

# CORS (comma-separated list of allowed origins)
CORS_ALLOWED_ORIGINS=https://your-app.vercel.app,https://www.your-app.vercel.app

# Upload limits
MAX_UPLOAD_SIZE_MB=50
ALLOWED_FILE_TYPES=.csv,.json,.xlsx,.xls
```

### Deploy

1. Click "Create Web Service"
2. Wait for deployment
3. Note the service URL (e.g., `https://clearcare-api.onrender.com`)
4. Test health endpoints:
   ```bash
   # Basic health check
   curl https://clearcare-api.onrender.com/healthz
   # Expected: {"status":"ok"}
   
   # Readiness check (verifies DB + JWKS)
   curl https://clearcare-api.onrender.com/readyz
   # Expected: {"status":"ready","timestamp":"...","checks":{"database":"ok","jwks":"ok"}}
   ```

## Step 5: Deploy Frontend (Vercel)

### Connect Repository

1. Go to Vercel Dashboard → New Project
2. Import your Git repository
3. Framework Preset: Next.js
4. **Root Directory**: `frontend`

### Environment Variables

Add in Vercel Project Settings → Environment Variables:

```bash
# Auth0
AUTH0_SECRET=<generate-with-openssl-rand-hex-64>
AUTH0_BASE_URL=https://your-app.vercel.app
AUTH0_ISSUER_BASE_URL=https://your-tenant.auth0.com
AUTH0_CLIENT_ID=<from-auth0-application>
AUTH0_CLIENT_SECRET=<from-auth0-application>
AUTH0_AUDIENCE=https://api.clearcare.io

# API
NEXT_PUBLIC_API_BASE_URL=https://clearcare-api.onrender.com
NEXT_PUBLIC_API_URL=https://clearcare-api.onrender.com

# App Configuration
NEXT_PUBLIC_APP_NAME=ClearCare Platform
```

### Deploy

1. Click "Deploy"
2. Wait for build and deployment
3. Visit your app: `https://your-app.vercel.app`

## Step 6: Seed Production Data

### Create Initial Tenant

SSH into API server or use Render Shell:

```bash
# Render: Dashboard → Shell
python scripts/seed.py
```

Or manually via API:

```bash
curl -X POST https://clearcare-api.onrender.com/tenants \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "hospital-a",
    "name": "Hospital A",
    "s3_bucket": "clearcare-prod-uploads",
    "plan_tier": "enterprise"
  }'
```

### Create Admin User in Auth0

1. Go to Auth0 Dashboard → User Management → Users
2. Create new user
3. Set user metadata:
   ```json
   {
     "tenant_id": "<tenant-id-from-above>",
     "role": "admin"
   }
   ```

## Step 7: Configure Custom Domain (Optional)

### API (Render)

1. Go to your service → Settings → Custom Domains
2. Add `api.clearcare.io`
3. Update DNS with CNAME record

### Frontend (Vercel)

1. Go to Project Settings → Domains
2. Add `clearcare.io` and `www.clearcare.io`
3. Update DNS

### Update Auth0

Update Allowed Callback URLs, Logout URLs, and Origins with new domains.

## Step 8: Monitoring & Logging

### Render

- View logs: Dashboard → Logs
- Metrics: Dashboard → Metrics
- Set up alerts

### Vercel

- Analytics: Project → Analytics
- Logs: Deployments → Function Logs

### Database

- Render PostgreSQL: Metrics in dashboard
- AWS RDS: CloudWatch metrics

## Environment-Specific Configuration

### Development Environment

For local development, use these settings:

```bash
# .env (API)
DEBUG=true
DEV_BYPASS_AUTH=true
S3_PROVIDER=MINIO
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# .env.local (Frontend)
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_AUTH0_DOMAIN=your-dev-tenant.auth0.com
NEXT_PUBLIC_AUTH0_CLIENT_ID=your-dev-client-id
NEXT_PUBLIC_AUTH0_AUDIENCE=https://api.clearcare.io
NEXT_PUBLIC_AUTH0_REDIRECT_URI=http://localhost:3000
NEXT_PUBLIC_AUTH0_CACHE_LOCATION=localstorage
```

### Production Environment

For production deployment:

```bash
# Render (API)
DEBUG=false
DEV_BYPASS_AUTH=false
S3_PROVIDER=AWS
CORS_ALLOWED_ORIGINS=https://your-app.vercel.app,https://www.your-app.vercel.app

# Vercel (Frontend)
NEXT_PUBLIC_API_BASE_URL=https://clearcare-api.onrender.com
NEXT_PUBLIC_AUTH0_DOMAIN=your-prod-tenant.auth0.com
NEXT_PUBLIC_AUTH0_CLIENT_ID=your-prod-client-id
NEXT_PUBLIC_AUTH0_AUDIENCE=https://api.clearcare.io
NEXT_PUBLIC_AUTH0_REDIRECT_URI=https://your-app.vercel.app
NEXT_PUBLIC_AUTH0_CACHE_LOCATION=localstorage
```

### Health Endpoints

The API provides two health endpoints for monitoring:

- **`GET /healthz`**: Basic health check, returns `{"status":"ok"}` if service is running
- **`GET /readyz`**: Readiness check, verifies database connectivity and JWKS warm-up (if not in dev mode)

Use these endpoints for:
- Load balancer health checks
- Kubernetes readiness/liveness probes
- Monitoring system health checks

## Step 9: Security Checklist

- [ ] `DEBUG=false` in production
- [ ] Strong `SECRET_KEY` generated
- [ ] Auth0 production tenant (not dev)
- [ ] S3 bucket not publicly accessible
- [ ] Database not publicly accessible (Render internal URL)
- [ ] CORS restricted to your domain
- [ ] HTTPS enforced everywhere
- [ ] Environment variables not committed
- [ ] Regular backups enabled (DB, S3 versioning)
- [ ] Monitoring and alerts configured

## Troubleshooting

### API won't start

- Check logs in Render
- Verify DATABASE_URL is correct
- Ensure migrations ran: `alembic upgrade head`
- Test health endpoints:
  ```bash
  curl https://your-api.onrender.com/healthz
  curl https://your-api.onrender.com/readyz
  ```

### Frontend auth fails

- Verify Auth0 callback URLs match exactly
- Check `AUTH0_SECRET` is set
- Ensure `AUTH0_AUDIENCE` matches API identifier

### File uploads fail

- Check S3 credentials
- Verify bucket permissions
- Check CORS in S3 bucket settings

### Tenant isolation issues

- Verify RLS policies are enabled
- Check `app.tenant_id` is being set in logs
- Ensure migrations applied correctly

## Scaling

### API

- Render: Upgrade instance type
- Add horizontal scaling (multiple instances)
- Use Redis for caching (optional)

### Database

- Upgrade Render PostgreSQL plan
- Or migrate to AWS RDS with read replicas

### S3

- S3 scales automatically
- Consider CloudFront CDN for downloads

## Backup & Recovery

### Database

- Render: Automatic daily backups
- Manual backup: `pg_dump` via Shell

### S3

- Enable versioning (already set)
- Consider cross-region replication

## Cost Estimation

Monthly costs for small-medium usage:

- **Render API**: $7-21 (Starter/Standard)
- **Render PostgreSQL**: $7 (Starter)
- **Vercel**: Free (Hobby) or $20 (Pro)
- **AWS S3**: ~$5 (100GB storage)
- **Auth0**: Free (up to 7,000 users)

**Total**: ~$19-53/month

## Support

For deployment issues:
- Render: https://render.com/docs
- Vercel: https://vercel.com/docs
- Auth0: https://auth0.com/docs

---

Last updated: 2025-10-28

