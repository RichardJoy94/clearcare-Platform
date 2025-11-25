/**
 * API route to get Auth0 access token for client-side requests.
 */
import { getAccessToken } from '@auth0/nextjs-auth0';
import { NextResponse } from 'next/server';

export async function GET() {
  try {
    const { accessToken } = await getAccessToken();
    return NextResponse.json({ accessToken });
  } catch (error) {
    console.error('Failed to get access token:', error);
    return NextResponse.json({ accessToken: null }, { status: 401 });
  }
}

