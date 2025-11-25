# Verify Auth0 Application Exists - Step by Step

## The Problem

"Unknown client" means Auth0 cannot find the Client ID `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK` in your tenant.

## Step-by-Step Verification

### Step 1: Verify Tenant Name
1. Look at the **top left** of your Auth0 dashboard
2. The tenant name should be: `dev-ab8dk3wxcfj2hw5d`
3. This MUST match the domain in the error: `dev-ab8dk3wxcfj2hw5d.us.auth0.com`

### Step 2: List All Applications
1. Go to: **Applications** → **Applications** (in left sidebar)
2. **Count** how many applications you see
3. **List the names** of all applications
4. Do you see one named **"clearcare-web"**?

**If you DON'T see "clearcare-web":**
- The application might have been deleted
- OR you're in the wrong tenant
- **Solution**: Create a new application (see below)

### Step 3: Open the Application
1. Click on the application named **"clearcare-web"**
2. You should see the Settings page

### Step 4: Verify Client ID Exactly
1. On the Settings page, find the **"Client ID"** field
2. **Click the copy icon** next to it (don't manually type it!)
3. Open a text editor (Notepad, VS Code, etc.)
4. Paste the Client ID
5. Compare it character-by-character with: `01T3ol1Qimi9ccoc8czEP90bh18ZgdCK`

**Check for:**
- Exact match (case-sensitive)
- No extra spaces
- No line breaks
- First character is `0` (zero), not `O` (letter O)
- Characters match exactly

### Step 5: Check Application Status
While on the Settings page, look for:
- A **"Disable"** button → Application is **ENABLED** ✓
- An **"Enable"** button → Application is **DISABLED** ✗ (click Enable!)
- Any error messages or warnings

### Step 6: Verify Application Type
1. Scroll down to **"Application Properties"** section
2. Find **"Application Type"** dropdown
3. It MUST say **"Single Page Application"**
4. If it says "Regular Web Application", **change it** to "Single Page Application"
5. Click **"Save Changes"**

## If Application Doesn't Exist or Can't Find It

### Option A: Create New Application
1. Go to: **Applications** → **Create Application**
2. Name: `clearcare-web-dev`
3. Application Type: **Single Page Application**
4. Click **Create**
5. **Copy the NEW Client ID** (it will be different!)
6. Update docker-compose.yml with the new Client ID
7. Configure:
   - Allowed Callback URLs: `http://localhost:3000/`, `http://localhost:3000`
   - Allowed Logout URLs: `http://localhost:3000/`, `http://localhost:3000`
   - Allowed Web Origins: `http://localhost:3000`
   - Grant Types → Enable: Authorization Code, Refresh Token

### Option B: Check if Application is in Different Tenant
1. Check if you have multiple Auth0 accounts/tenants
2. Verify you're logged into the correct one
3. The tenant name should match: `dev-ab8dk3wxcfj2hw5d`

## After Verification

Once you've verified:
1. Share what you found:
   - Does "clearcare-web" exist?
   - What is the exact Client ID shown (copy-paste it)?
   - Is the Application Type "Single Page Application"?
   - Is the application enabled?
2. Then we can fix the configuration accordingly

