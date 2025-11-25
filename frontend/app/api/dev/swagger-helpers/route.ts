import { NextResponse } from 'next/server';

export async function GET() {
  if (process.env.NODE_ENV === 'production') {
    return NextResponse.json(
      { ok: false, error: 'Not available in production' },
      { status: 404 },
    );
  }

  try {
    const globalAny = globalThis as Record<string, any>;
    const hasAuth =
      typeof globalAny.clearcareAuth?.getAccessToken === 'function';
    const bearer = hasAuth ? await globalAny.clearcareAuth.getAccessToken() : null;

    return NextResponse.json({
      ok: true,
      note: 'Use the values below in Swagger Authorize dialog and as X-Tenant-Id header',
      bearer,
      tenant_id_hint: 'Paste the UUID you see in the dashboard Tenant ID box',
    });
  } catch (e) {
    return NextResponse.json({ ok: false, error: String(e) }, { status: 500 });
  }
}
