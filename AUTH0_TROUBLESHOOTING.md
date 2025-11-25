# Auth0 400 Bad Request Troubleshooting

If you're still getting a 400 error after configuring Auth0, follow these steps in order:

## Step 1: Verify Application Type (MOST COMMON ISSUE)

1. Go to Auth0 Dashboard: https://manage.auth0.com/
2. Navigate to: **Applications** → Your App → **Settings**
3. Look for **Application Type** dropdown (usually near the top)
4. **CRITICAL**: It must say **"Single Page Application"**
   - If it says "Regular Web Application", change it to "Single Page Application"
   - Click **Save Changes**
5. Wait 30 seconds for changes to propagate

## Step 2: Verify Callback URLs Match Exactly

The redirect URI must match EXACTLY (case-sensitive, trailing slashes matter):

1. In Auth0 Dashboard → Applications → Settings
2. **Allowed Callback URLs** should contain:
   ```
   http://localhost:3000/
   http://localhost:3000
   ```
3. **Remove any extra URLs** that aren't needed (like `/api/auth/callback` or `/dashboard`)
4. Click **Save Changes**

## Step 3: Check Auth0 Logs

1. Go to Auth0 Dashboard → **Monitoring** → **Logs**
2. Look for the most recent failed login attempt
3. Click on it to see the detailed error message
4. Look for lines mentioning "redirect_uri" or "callback"

Common log messages:
- `"redirect_uri mismatch"` → Callback URL doesn't match
- `"invalid_client"` → Application Type might be wrong
- `"unsupported_response_type"` → Application Type is wrong

## Step 4: Verify Client ID

In your browser console, you should see:
```
[Auth Client] Provider check: {auth0ClientId: '01T3ol1Qim...'}
```

If it shows `'empty'`, the environment variable isn't being read. Check:
- Docker container has the env var: `docker compose exec frontend printenv | grep NEXT_PUBLIC_AUTH0_CLIENT_ID`
- Browser has the env var at runtime (Next.js exposes `NEXT_PUBLIC_*` vars)

## Step 5: Try Clearing Auth0 Cache

Sometimes Auth0 caches the old configuration:

1. Wait 1-2 minutes after making changes
2. Clear your browser cache (Ctrl+Shift+Delete)
3. Try in an incognito/private window
4. Try the login again

## Step 6: Check Redirect URI in Browser

When you click "Sign In", check the browser address bar. It should show:
```
dev-ab8dk3wxcfj2hw5d.us.auth0.com/authorize?...&redirect_uri=http%3A%2F%2Flocalhost%3A3000%2F&...
```

The `redirect_uri` parameter (URL-decoded) should be exactly `http://localhost:3000/`

## Still Not Working?

If you've completed all steps and still get a 400 error:

1. Check Auth0 logs (Step 3) and share the specific error message
2. Verify the Application Type one more time - this is the #1 cause
3. Make sure you clicked "Save Changes" after each modification
4. Wait at least 30 seconds after saving changes before testing

