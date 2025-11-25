# ClearCare Platform - Deployment Checklist

## ✅ Current Status: Auth0 Working!

Authentication is now functional:
- ✅ Auth0 login redirects correctly
- ✅ Users can create accounts and log in
- ✅ Authentication state is working (`isAuthenticated()` returns `true`)
- ⚠️ Minor "Invalid state" error in console (non-blocking, will fix)

## Pre-Deployment Requirements

### 1. Auth0 Configuration Updates (REQUIRED)

When deploying to production, update these in Auth0 Dashboard → Applications → clearcare-web-dev:

**Allowed Callback URLs:**
```
https://your-production-domain.com/
https://your-production-domain.com
http://localhost:3000/
http://localhost:3000
```

**Allowed Logout URLs:**
```
https://your-production-domain.com/
https://your-production-domain.com
```

**Allowed Web Origins:**
```
https://your-production-domain.com
http://localhost:3000
```

### 2. Environment Variables

Update these for production:

**Frontend (`docker-compose.yml` or production env):**
```bash
NEXT_PUBLIC_AUTH0_DOMAIN=dev-ab8dk3wxcfj2hw5d.us.auth0.com
NEXT_PUBLIC_AUTH0_CLIENT_ID=2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c
NEXT_PUBLIC_AUTH0_AUDIENCE=https://clearcare-api
NEXT_PUBLIC_AUTH0_REDIRECT_URI=https://your-production-domain.com/
NEXT_PUBLIC_API_BASE_URL=https://api.your-production-domain.com
```

**Backend (`api/.env`):**
```bash
AUTH_PROVIDER=auth0
AUTH0_DOMAIN=dev-ab8dk3wxcfj2hw5d.us.auth0.com
AUTH0_AUDIENCE=https://clearcare-api
AUTH0_CLIENT_ID=2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c
AUTH0_CLIENT_SECRET=<your-client-secret>
DATABASE_URL=<production-database-url>
S3_PROVIDER=AWS
S3_ACCESS_KEY=<production-s3-key>
S3_SECRET_KEY=<production-s3-secret>
S3_BUCKET=<production-bucket>
S3_REGION=<production-region>
```

### 3. Database

- ✅ Alembic migrations working
- ⚠️ Ensure production database is created and migrations run
- ⚠️ Verify RLS policies are enabled on production DB

### 4. AWS S3

- ✅ S3 integration code complete
- ⚠️ Create production S3 bucket
- ⚠️ Configure CORS for production domain
- ⚠️ Update bucket CORS to allow your production domain

### 5. Security Checklist

- [ ] Change `SECRET_KEY` in production (currently using dev key)
- [ ] Disable `DEBUG` mode in production
- [ ] Use HTTPS only in production
- [ ] Verify CORS settings allow only production domains
- [ ] Ensure Auth0 Client Secret is secure (not in git)

### 6. Testing Before Deployment

Run these tests:

1. **Authentication Flow:**
   - [x] Sign in redirects to Auth0 ✓
   - [x] Login works ✓
   - [x] User can access protected pages ✓
   - [ ] Logout works correctly
   - [ ] Token refresh works

2. **Tenant Management:**
   - [ ] Create tenant
   - [ ] List tenants
   - [ ] Select tenant
   - [ ] Tenant context persists

3. **File Operations:**
   - [ ] Upload file with presigned URL
   - [ ] Validate file
   - [ ] View runs list
   - [ ] View run details

4. **API Endpoints:**
   - [ ] `/me` returns user info
   - [ ] `/runs` returns runs (with tenant)
   - [ ] `/tenants` works (admin only)

### 7. Known Issues to Fix

- [ ] "Invalid state" error in callback (minor, doesn't block functionality)
- [ ] `/me` endpoint still returning 401 (needs investigation)
- [ ] Tenant selection/creation flow needs testing

## Deployment Platforms

### Option 1: Vercel (Frontend) + Railway/Render (Backend)

**Frontend:**
- Deploy Next.js app to Vercel
- Set environment variables in Vercel dashboard
- Update Auth0 callback URLs

**Backend:**
- Deploy FastAPI to Railway or Render
- Set environment variables
- Run migrations on deploy

### Option 2: Docker Compose (Full Stack)

- Update `docker-compose.yml` with production env vars
- Deploy to EC2, DigitalOcean, etc.
- Use production domain names

### Option 3: Kubernetes

- Create K8s manifests
- Deploy frontend and backend as separate services
- Use Ingress for routing

## Next Steps

1. Fix the "Invalid state" error (non-critical)
2. Test `/me` endpoint with Auth0 token
3. Complete tenant selection flow testing
4. Test full upload/validation workflow
5. Update Auth0 URLs for production domain
6. Deploy!

