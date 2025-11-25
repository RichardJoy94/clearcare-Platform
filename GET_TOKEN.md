# How to Get Your Auth0 Token for Swagger Testing

## Method 1: Browser Console on Frontend (Easiest)

**IMPORTANT**: You must run this command on the **frontend** (`localhost:3000`), NOT in Swagger UI (`localhost:8000`).

1. Open your browser on `http://localhost:3000` (the frontend)
2. Press F12 to open Developer Tools
3. Go to the Console tab
4. Run this command:
   ```javascript
   await (await import('/@/app/auth/client')).getAccessToken()
   ```
   OR simply:
   ```javascript
   copy(await (await import('/@/app/auth/client')).getAccessToken())
   ```
   (The `copy()` function will copy the token to your clipboard automatically)
5. Copy the token that appears (it will be a long JWT string)
6. **Navigate to** `http://localhost:8000/docs` (Swagger UI)
7. Click the "Authorize" button (top right, lock icon)
8. Paste the token (without "Bearer" prefix) into the "Value" field
9. Click "Authorize"
10. Click "Close"

## Method 2: Check localStorage

1. Open Developer Tools (F12)
2. Go to Application tab → Local Storage → `http://localhost:3000`
3. Look for keys starting with `auth0spajs::`
4. Find the one with your client ID: `auth0spajs::http://localhost:3000::2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c`
5. Copy the value and parse it as JSON
6. Look for `access_token` field
7. Copy that token value

## Method 3: Use the Help Endpoint

1. Visit `http://localhost:8000/auth-token-help` in your browser
2. Follow the instructions shown

## Notes

- Tokens expire after some time (usually 24 hours)
- If you get 401 errors, the token may have expired - log out and log back in
- Always paste the token WITHOUT the "Bearer " prefix in Swagger UI
- The token is specific to your Auth0 session

