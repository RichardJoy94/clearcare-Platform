'use client';

import { Auth0Client } from '@auth0/auth0-spa-js';

const DOMAIN = process.env.NEXT_PUBLIC_AUTH0_DOMAIN!;
const CLIENT_ID = process.env.NEXT_PUBLIC_AUTH0_CLIENT_ID!;
const AUDIENCE = process.env.NEXT_PUBLIC_AUTH0_AUDIENCE!;

let authClient: Auth0Client | null = null;
let initialized = false;

function ensureBrowser(): boolean {
  return typeof window !== 'undefined';
}

export function getAuthClient(): Auth0Client | null {
  if (!ensureBrowser()) return null;

  if (!authClient) {
    authClient = new Auth0Client({
      domain: DOMAIN,
      clientId: CLIENT_ID,
      authorizationParams: {
        audience: AUDIENCE,
        redirect_uri: window.location.origin,
        scope: 'openid profile email',
      },
      cacheLocation: 'memory',
      useRefreshTokens: false,
    });
  }

  return authClient;
}

/** Call once on first mount to complete Auth0 redirect if present. */
export async function handleRedirectIfNeeded(): Promise<void> {
  if (!ensureBrowser()) return;
  if (initialized) return;
  initialized = true;

  const client = getAuthClient();
  if (!client) return;

  try {
    const hasParams =
      window.location.search.includes('code=') &&
      window.location.search.includes('state=');
    if (hasParams) {
      await client.handleRedirectCallback();
      window.history.replaceState({}, document.title, window.location.pathname);
    }
  } catch (err) {
    console.debug('[Auth] handleRedirectCallback ignored/failed:', err);
  }
}

/** Never throws. Returns a bearer token or null. */
export async function getAccessTokenSafe(): Promise<string | null> {
  if (!ensureBrowser()) return null;
  const client = getAuthClient();
  if (!client) return null;

  try {
    const token = await client.getTokenSilently({ detailedResponse: false });
    return token ?? null;
  } catch (err) {
    console.debug('[Auth] getTokenSilently failed (proceed unauthenticated):', err);
    return null;
  }
}

/** Lightweight “am I signed in” check; never throws. */
export async function isAuthenticated(): Promise<boolean> {
  if (!ensureBrowser()) return false;
  const client = getAuthClient();
  if (!client) return false;

  try {
    return (await client.isAuthenticated()) ?? false;
  } catch {
    return false;
  }
}

export async function login(): Promise<void> {
  const client = getAuthClient();
  if (!client) return;
  await client.loginWithRedirect();
}

export async function logout(): Promise<void> {
  const client = getAuthClient();
  if (!client) return;
  await client.logout({
    logoutParams: {
      returnTo: ensureBrowser() ? window.location.origin : undefined,
    },
  });
}

export async function getUser(): Promise<Record<string, unknown> | null> {
  if (!ensureBrowser()) return null;
  const client = getAuthClient();
  if (!client) return null;

  try {
    return (await client.getUser()) ?? null;
  } catch (err) {
    console.debug('[Auth] getUser failed:', err);
    return null;
  }
}

/** Expose a small dev tools shim on window for manual testing. */
export const clearcareAuth = {
  getAccessToken: getAccessTokenSafe,
  isAuthenticated,
};

if (ensureBrowser()) {
  (globalThis as any).clearcareAuth = clearcareAuth;
}

