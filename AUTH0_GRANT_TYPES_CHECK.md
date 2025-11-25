# Auth0 Grant Types Configuration

## Critical: Grant Types Must Be Enabled

For Single Page Applications using the Authorization Code flow with PKCE, you need to ensure the correct Grant Type is enabled in Auth0.

### Steps to Check/Enable Grant Types:

1. **Go to Auth0 Dashboard**: https://manage.auth0.com/
2. **Navigate to**: Applications → Your App → **Settings** tab
3. **Scroll down** to the **"Advanced Settings"** section
4. **Click "Advanced Settings"** to expand it
5. **Click on the "Grant Types" tab**
6. **Verify these Grant Types are ENABLED** (checked):
   - ✅ **Authorization Code** (REQUIRED for SPAs)
   - ✅ **Refresh Token** (if using refresh tokens)
   - ❌ **Implicit** (NOT needed for SPAs with PKCE)
   - ❌ **Client Credentials** (NOT needed for SPAs)

7. **If "Authorization Code" is not checked:**
   - Check the box for "Authorization Code"
   - Click **Save Changes**
   - Wait 30 seconds for changes to propagate

### Why This Matters:

The Auth0 SPA SDK uses the **Authorization Code flow with PKCE** (Proof Key for Code Exchange). This is the secure standard for SPAs. If this grant type is not enabled, Auth0 will reject the authorization request with a 400 error.

### Additional Settings to Verify:

While in **Advanced Settings** → **OAuth** tab:

1. **OAuth 2.0:**
   - ✅ OAuth 2.0 should be enabled

2. **JSON Web Token (JWT):**
   - ✅ JWT should be enabled if you're using JWT tokens

3. **Open ID Connect:**
   - ✅ OpenID Connect should be enabled

4. **Skip Consent:**
   - If your app is first-party and trusted, you can enable "Skip Consent" for better UX
   - This is optional but recommended for internal apps

After making changes:
- Click **Save Changes** at the bottom
- Wait 30-60 seconds
- Try logging in again

