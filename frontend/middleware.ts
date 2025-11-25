import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  // Check if using Auth0 provider
  const authProvider = process.env.NEXT_PUBLIC_AUTH_PROVIDER || 'auth0';
  
  if (authProvider === 'mock') {
    // For mock provider, just pass through
    return NextResponse.next();
  }
  
  // For Auth0 provider, we could add Auth0 middleware here
  // For now, just pass through to avoid issues
  return NextResponse.next();
}

export const config = {
  matcher: [
    /*
     * Match all request paths except:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     * - public folder
     */
    '/((?!_next/static|_next/image|favicon.ico|public).*)',
  ],
};