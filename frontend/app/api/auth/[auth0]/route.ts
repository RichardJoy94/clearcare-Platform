/**
 * Auth0 dynamic route handler.
 * Handles login, logout, callback, etc.
 */
import { handleAuth } from '@auth0/nextjs-auth0';

export const GET = handleAuth();

