# Tenant Diagnostics & Troubleshooting

## Quick Checks

1. Ensure the API is running and migrations are applied:
   ```bash
   make up
   make dev-reset
   ```
2. Confirm health and diagnostics:
   ```bash
   curl -s http://localhost:8000/healthz | jq
   curl -s http://localhost:8000/__debug/tenants/status | jq
   ```

The diagnostics endpoint reports:
- Auth context (`sub`, `email`, `role`, scopes)
- Incoming tenant headers (should be empty for admin calls)
- Current PostgreSQL user and session user
- `app.tenant_id` GUC value (should be null for admin routes)
- RLS status and active policies for the `tenants` table

## Resolved

- Applied Alembic revision `20251109_tenant_admin` to add `tenants.created_by`, convert `tenants.slug` to `citext`, and keep a case-insensitive unique constraint.
- Hardened earlier migrations so they can be replayed on a fresh database without duplicate constraint/index failures.
- Updated `make dev-reset` to rebuild containers, apply migrations, ensure extensions (`uuid-ossp`, `pgcrypto`, `citext`), install the permissive dev RLS policy, and seed the QA tenant.
- Added smoke coverage for `/healthz`, `/__debug/tenants/status`, GET `/tenants`, and POST `/tenants` (expect 201 or 409).

## Common Issues

| Symptom | Likely Cause | Fix |
| --- | --- | --- |
| `403` on `/tenants` | Missing admin role or `DEV_BYPASS_AUTH=false` | Provide bearer token with `https://clearcare.io/role=admin` or enable bypass in `.env` |
| `409 slug already exists` | Duplicate slug (case-insensitive) | Choose a different slug or delete the existing tenant |
| `RLS denied` errors | RLS policy missing for dev | Ensure `DEV_RELAX_TENANTS_RLS=true` and rerun `make dev-reset` |
| 500 with diagnostics hint | Database misconfiguration | Run diagnostics endpoint, inspect logs (search for `pgcode`) |

## Smoke Test

Run the full smoke script to validate tenant admin endpoints:
```bash
make smoke
# or with real token
BEARER="Bearer <token>" make smoke
```

The script verifies:
- `/healthz`
- `/__debug/tenants/status`
- `/tenants` (before/after creation)
- `/tenants` POST with `QA Hospital`

All steps must succeed; failures exit non-zero with context.
