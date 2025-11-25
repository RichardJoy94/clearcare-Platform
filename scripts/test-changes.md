# Testing Checklist After Code Changes

Since I cannot directly run the application in a browser, please use this checklist after each update:

## Quick Verification Steps

### 1. Syntax & Structure Checks
- [ ] Run `read_lints` on changed files - should show no errors
- [ ] Check that all imports are valid
- [ ] Verify React components are properly exported
- [ ] Ensure FastAPI routes use correct dependency injection

### 2. Frontend Changes (React/Next.js)
- [ ] Open browser console (F12) - check for runtime errors
- [ ] Verify UI elements render correctly
- [ ] Test button clicks and verify console logs appear
- [ ] Check Network tab for failed requests
- [ ] Verify localStorage operations (tenant_id, auth tokens)

### 3. Backend Changes (FastAPI)
- [ ] Restart API container: `docker compose restart api`
- [ ] Check API logs: `docker compose logs api --tail 50`
- [ ] Test endpoints in Swagger UI: `http://localhost:8000/docs`
- [ ] Verify CORS headers are present in response
- [ ] Check for 500 errors in logs

### 4. Common Issues to Watch For

**CORS Errors:**
- Check `allow_origins` in `main.py` includes `http://localhost:3000`
- Verify `allow_headers` includes all required headers
- Restart API container after CORS changes

**Dialog/Modal Not Opening:**
- Dialog components must be always rendered (not conditionally)
- Check `open` prop is correctly bound to state
- Verify `onOpenChange` handler updates state correctly

**500 Internal Server Error:**
- Check database dependency injection (use `get_db_with_tenant` for tenant-aware endpoints)
- Verify async generators are properly yielded
- Check API logs for Python stack traces

**401/403 Errors:**
- Verify Auth0 token is being attached to requests
- Check `X-Tenant-Id` header is sent when tenant is selected
- Verify backend can extract tenant_id from header or token

### 5. Automated Checks I Can Do
- ✅ Syntax validation via linters
- ✅ Import resolution checks
- ✅ Code structure verification
- ✅ Pattern matching for common mistakes
- ❌ Cannot: Run browser, test UI interactions, verify network requests in real-time

## When Reporting Issues

Please include:
1. Console logs (especially errors)
2. Network tab showing failed requests
3. API container logs: `docker compose logs api --tail 100`
4. Steps to reproduce
5. Expected vs actual behavior

