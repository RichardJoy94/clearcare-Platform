# Auth0 Configuration Guide

## Required Auth0 Dashboard Settings

To fix the 400 Bad Request error, you need to configure the following in your Auth0 Dashboard:

### 1. Allowed Callback URLs
Go to: **Applications** → Your App → **Settings** → **Allowed Callback URLs**

Add both of these (Auth0 requires exact matches):
```
http://localhost:3000/
http://localhost:3000
```

### 2. Allowed Logout URLs
Go to: **Applications** → Your App → **Settings** → **Allowed Logout URLs**

Add:
```
http://localhost:3000/
http://localhost:3000
```

### 3. Allowed Web Origins
Go to: **Applications** → Your App → **Settings** → **Allowed Web Origins**

Add:
```
http://localhost:3000
```

### 4. Application Type (CRITICAL)
**This is the most important step!**

1. Go to: **Applications** → Your App → **Settings**
2. Scroll to the **Application Type** section
3. Select **Single Page Application** (NOT Regular Web Application)
4. Click **Save Changes**

If this is not set correctly, Auth0 will reject the authorization request with a 400 error.

### 5. Verify Settings
- **Domain**: `dev-ab8dk3wxcfj2hw5d.us.auth0.com`
- **Client ID**: `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK`
- **Audience**: `https://clearcare-api`

After making these changes, click **Save Changes** at the bottom of the Auth0 dashboard.

## Testing
1. Clear browser storage (localStorage, sessionStorage)
2. Hard refresh the browser (Ctrl+Shift+R)
3. Click "Sign In" - should redirect to Auth0 login page
4. After login, should redirect back to `http://localhost:3000/`
5. Should be authenticated and see your email in the navbar

