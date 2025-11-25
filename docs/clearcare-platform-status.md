# ClearCare Platform – Auth0 & Tenant Flow Status

Updated: 2025-11-10  
Author: GPT-5 Codex (Cursor agent)

This document summarizes the current end-to-end setup for authentication, tenant handling, uploads, and error mitigation across the ClearCare Platform MVP. Share this with project managers, QA, or new engineers to get them aligned on the latest configuration and known behaviours.

---

## 1. Auth Providers & Runtime Selection

- `frontend/app/auth/client.ts` resolves the active provider at runtime via `resolveAuthProvider()`.
- Primary mode is **Auth0**. A mock mode exists for fallback but is disabled when required env vars are populated.
- Helper functions (`login`, `logout`, `getAccessToken`, `getUser`, `isAuthenticated`) proxy to the correct provider automatically.
- For debugging, run auth helpers directly in the browser console:
  ```js
  await globalThis.clearcareAuth.getAccessToken();
  await globalThis.clearcareAuth.logout();
  ```
  (Helpers are exposed via `globalThis.clearcareAuth` in dev bundles.)
- Dev-only helper endpoint: `GET http://localhost:3000/api/dev/swagger-helpers` returns a ready-to-paste `Bearer` token and `X-Tenant-Id` header for Swagger (only exposed when `NODE_ENV !== "production"`).

### Required Frontend Env Vars
Defined in `docker-compose.yml` under `frontend`:
| Key | Value (dev) | Notes |
| --- | --- | --- |
| `NEXT_PUBLIC_AUTH_PROVIDER` | `auth0` | Enables Auth0 mode |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | Must match backend |
| `NEXT_PUBLIC_AUTH0_DOMAIN` | `dev-ab8dk3wxcfj2hw5d.us.auth0.com` | Auth0 tenant domain |
| `NEXT_PUBLIC_AUTH0_CLIENT_ID` | `2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c` | Latest SPA client |
| `NEXT_PUBLIC_AUTH0_AUDIENCE` | `https://clearcare-api` | Matches API identifier |
| `NEXT_PUBLIC_AUTH0_REDIRECT_URI` | `http://localhost:3000/` | Root page; SPA SDK handles callback |
| `NEXT_PUBLIC_AUTH_AUDIENCE` | `https://clearcare-api` | Used by SPA helper when requesting tokens |

### Required Backend Env Vars
Defined in `docker-compose.yml` under `api`:
| Key | Value (dev) | Notes |
| --- | --- | --- |
| `AUTH_PROVIDER` | `auth0` | Keeps backend aligned with frontend |
| `AUTH0_DOMAIN` | `dev-ab8dk3wxcfj2hw5d.us.auth0.com` | JWT issuer domain |
| `AUTH0_AUDIENCE` | `https://clearcare-api` | Should match Auth0 API identifier |
| `AUTH0_ISSUER` / `AUTH0_ISSUER_BASE_URL` | `https://dev-ab8dk3wxcfj2hw5d.us.auth0.com/` | trailing slash required |
| `AUTH0_CLIENT_ID` | `2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c` | Used for token refresh (future) |
| `AUTH0_CLIENT_SECRET` | `<set in api/.env>` | Must be populated locally; Compose currently expects `.env` to provide it |
| `DEV_BYPASS_AUTH` | `false` | Require real Auth0 tokens locally (toggle to true only when debugging auth) |

- Backend uses Auth0 JWKS for token validation (`api/app/core/auth/auth0_provider.py`). Ensure Auth0 application is set to “Single Page Application” with PKCE enabled.
- Swagger / interactive docs require a bearer token. Obtain via console helper:  
  ```js
  await globalThis.clearcareAuth.getAccessToken();
  ```  
  Paste into Swagger’s “Authorize” dialog with the `Bearer <token>` format.

---

## 2. Tenant Handling & Context

- Tenant identifiers persist in `localStorage["clearcare_tenant"]`, managed by `frontend/lib/tenants.ts`. The helper dispatches the `clearcare-tenant-changed` event whenever the ID changes so listeners (dashboard, upload page, Axios interceptor) can react immediately.
- The dev reset script (`make dev-reset`) seeds both the demo tenant and a sample run so dashboards render data on first load.
- `frontend/lib/api.ts` injects tenant data only on scoped endpoints (`/runs`, `/upload`, `/tenants/resolve`, `/tenant-context`) via the `X-Tenant-Id` header.
- Backend resolves tenant context in `api/app/core/security.py` (with an opt-in `DEV_BYPASS_AUTH` toggle that defaults to `false`) and `api/app/core/db.py`.
- The tenant selector modal calls `searchTenants()` and writes back through `setActiveTenantId(<uuid>, <slug?>)`, which updates local storage and the store.
- For Swagger requests add header `X-Tenant-Id: <tenant uuid>` if the token lacks the claim.
- `/runs` endpoints require the `X-Tenant-Id` header for per-tenant listings; admin requests without the header return 400.

---

## 3. File Uploads & Storage

- Local dev uses **MinIO** instead of AWS to avoid credential/cost issues. Config:
  - `S3_PROVIDER=MINIO`
  - `MINIO_ENDPOINT=http://minio:9000`
  - Access key/secret: `minioadmin`
  - Bucket: `clearcare-uploads` (auto-created on first upload)
- Upload flow (`frontend/app/api.ts::apiClient.uploadFileToAPI`):
  1. Collects selected file and current tenant ID.
  2. Sends multipart form to `/upload` with a serialized `tenant_json`.
  3. Backend reads file into memory, uploads to MinIO, writes metadata, and kicks off validation.
- Known limitations:
  - Auto-validation uses inline execution for now; long-running validations may block.
  - Ensure tenant context is valid; otherwise backend returns 403.

---

## 4. Error Handling Improvements

### Frontend
- Extensive console logging for auth (`Auth Client` prefix) and API interceptors.
- `dashboard/page.tsx` waits for authentication / token before hitting `/runs`, reducing 401 churn.
- Tenant selector dialog is permanently mounted; local storage + event dispatch keeps selection in sync without hydration mismatches.
- Manual toast + console warnings for search and upload failures.

### Backend
- `api/app/core/db.py` no longer wraps dependencies in `tenacity.retry`, preventing FastAPI from exposing sessions as async generators.
- `DEV_BYPASS_AUTH` in `security.py` short-circuits role checks during DEBUG; avoids 401s on `/tenants` while local Auth0 tokens lack role claims.
- Upload endpoint handles bucket auto-creation and wraps errors with actionable messages.
- CORS middleware whitelist includes tenant headers (`X-Tenant-Id`, `x-tenant-slug`).

---

## 5. Testing & Debug Checklist

1. **Auth0 Login**
   - Navigate to `/dashboard` → hit `Sign In`.
   - Auth0 hosted page should load; log in with test user.
   - After redirect, look for `[Auth Client] isAuthenticated() result: true`.

2. **Token Retrieval**
   - In console: `await globalThis.clearcareAuth.getAccessToken()`.
   - Or call the helper endpoint and copy the `bearer` value: `curl http://localhost:3000/api/dev/swagger-helpers`.
   - Paste into Swagger `Authorize`.

3. **Tenant Selection**
   - Open modal, enter tenant UUID or slug.
   - Success path: table of tenants renders; select “Use” to update local state.

4. **Runs List**
   - After auth + tenant selection, dashboard should load `/runs` (admin) without CORS or 500 errors.
   - Verify the response includes `Access-Control-Expose-Headers: X-Total-Count` and the header `X-Total-Count: <n>`.

5. **File Upload**
   - Choose CSV → `Upload & Validate`.
   - Expect toast with success message and run ID; MinIO bucket should show file under `{tenant}/{YYYY}/{MM}/{DD}/...`.

6. **Swagger Smoke Tests**
   - `GET /healthz` (no auth).
  - `GET /me` (requires bearer token).
  - `GET /runs` (requires bearer + tenant header).
  - `POST /upload` (use Swagger “Try it out” with multipart if needed).

---

## 6. Known Issues & Next Steps

- **Auth0 roles**: tokens currently lack `https://clearcare.io/role`; local bypass handles admin routes. For production, add a Rule or Action in Auth0 to include tenant/role claims.
- **Tenant claim**: same as above; backend falls back to header when claim absent.
- **Console helper**: `clearcareAuth` only defined in browser bundles; not available on server-side contexts.
- **Long-running validations**: consider background worker for scaling.
- **Docs**: `AUTH0_TROUBLESHOOTING.md`, `VERIFY_AUTH0_APP.md`, and this file should be kept in sync when configuration changes.

---

## 7. Key Files

| Area | File | Purpose |
| --- | --- | --- |
| Auth0 client logic | `frontend/app/auth/client.ts` | Provider resolution, login/logout, token helpers |
| API client | `frontend/lib/api.ts` | Axios instance with Auth0 & tenant interceptors |
| Tenant utilities | `frontend/lib/tenants.ts` | Local storage management, tenant search |
| Dashboard | `frontend/app/dashboard/page.tsx` | UI for runs, uploads, tenant selection |
| Backend security | `api/app/core/security.py` | Auth provider selection, tenant dependency |
| Database sessions | `api/app/core/db.py` | Async session factories (tenant-aware) |
| Upload router | `api/app/routers/uploads.py` | Handles file ingestion & validation trigger |
| Runs router | `api/app/routers/runs.py` | Lists tenant runs (requires `X-Tenant-Id`) and returns `X-Total-Count` |
| Runs service | `api/app/services/runs_service.py` | Shared query helper for recent runs |
| Compose config | `docker-compose.yml` | Service definitions and environment wiring |

---

## 8. Contacts / Escalation

- **Auth0 configuration**: verify client ID, domain, callback URLs, and SPA settings before escalating.
- **Storage issues**: confirm MinIO container is healthy (`docker compose ps`) and bucket exists via MinIO console (`http://localhost:9001`).
- **Token troubleshooting**: use console helper or `GET_TOKEN.md` instructions.

---

Keep this document updated whenever configuration, environments, or workflows change. It should serve as the single source of truth for project management reviews and onboarding.

