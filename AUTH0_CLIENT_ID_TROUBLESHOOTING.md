# Auth0 "Unknown Client" Troubleshooting

## Critical Checklist

Since you're getting "Unknown client" even though the Client ID appears to match, please verify these in order:

### 1. Verify You're Looking at the Correct Application

1. Go to Auth0 Dashboard: https://manage.auth0.com/
2. Navigate to: **Applications** → **Applications** (left sidebar)
3. **Count how many applications you have** - list them all
4. Find the application named **"clearcare-web"**
5. Click on it to open the Settings page
6. **Verify the Client ID shown** matches exactly: `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK`
7. **Check the Application Type** - it should say "Single Page Application" (NOT Regular Web Application)

### 2. Verify Application Status

While on the Settings page:
- Look for any status indicators (Enabled/Disabled)
- Check if there's a "Disable" button (if so, the app is enabled)
- Check if there's an "Enable" button (if so, the app is disabled - **enable it!**)

### 3. Check for Multiple Tenants/Environments

1. Look at the top left of Auth0 dashboard
2. Check the **tenant name** - should be `dev-ab8dk3wxcfj2hw5d`
3. Make sure you're not in a different tenant/environment
4. If you have multiple Auth0 accounts, make sure you're logged into the correct one

### 4. Verify Application Exists in This Tenant

The error "Unknown client" means Auth0 can't find that Client ID in this tenant. This could happen if:
- The application was deleted
- The application is in a different tenant
- There's a typo in the Client ID

**Quick Test:**
1. In Auth0 Dashboard → Applications → Applications
2. Search for: `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK`
3. If you can't find it, the application doesn't exist in this tenant

### 5. Check Application Configuration

1. While viewing the application Settings page
2. Verify these settings match:
   - **Name**: `clearcare-web`
   - **Client ID**: `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK`
   - **Application Type**: `Single Page Application`
   - **Allowed Callback URLs**: Should include `http://localhost:3000/` and `http://localhost:3000`

### 6. Try Creating a New Application

If the application truly doesn't exist or is corrupted:

1. Create a new application:
   - Auth0 Dashboard → Applications → Create Application
   - Name: `clearcare-web-dev`
   - Type: **Single Page Application**
   - Click Create
2. Copy the new **Client ID**
3. Configure the new application:
   - Allowed Callback URLs: `http://localhost:3000/`, `http://localhost:3000`
   - Allowed Logout URLs: `http://localhost:3000/`, `http://localhost:3000`
   - Allowed Web Origins: `http://localhost:3000`
   - Grant Types → Enable: Authorization Code, Refresh Token
4. Update docker-compose.yml with the new Client ID
5. Restart frontend container
6. Test again

### 7. Check Auth0 API Settings

1. Go to: **APIs** → **APIs** → Click on **"clearcare-api"**
2. Verify the **Identifier** is: `https://clearcare-api` (this matches your `audience`)
3. Go to **Machine To Machine Applications** tab
4. Verify your application (`clearcare-web`) is listed there
5. If not, you may need to authorize the application for this API

### 8. Verify No Hidden Characters

Sometimes copy/paste can introduce hidden characters:

1. In Auth0 Dashboard, click the copy icon next to Client ID
2. Paste it into a text editor
3. Compare character-by-character with what's in docker-compose.yml
4. Make sure there are no:
   - Extra spaces
   - Line breaks
   - Special characters
   - Leading/trailing spaces

## Quick Diagnostic Commands

Run these to verify your configuration:

```bash
# Check what Client ID the container is using
docker compose exec frontend printenv NEXT_PUBLIC_AUTH0_CLIENT_ID

# Check all Auth0 env vars
docker compose exec frontend printenv | grep AUTH0
```

## Still Not Working?

If you've verified all of the above and still get "Unknown client":

1. **Create a new Auth0 application** (step 6 above)
2. **Check Auth0 Support** - there might be a tenant-level issue
3. **Verify the tenant name** in the error logs matches your dashboard URL

The fact that it says "Unknown client" strongly suggests the Client ID doesn't exist in that Auth0 tenant, even if it appears to match visually.

