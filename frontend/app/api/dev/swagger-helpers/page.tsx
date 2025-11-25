'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { getActiveTenant } from '@/lib/tenants';

type ClearcareAuthHelpers = {
  getAccessToken?: () => Promise<string | null>;
};

export default function SwaggerHelpersPage() {
  const [bearerToken, setBearerToken] = useState<string>('');
  const [headerKey, setHeaderKey] = useState<string>('X-Tenant-Id');
  const [headerValue, setHeaderValue] = useState<string>('');
  const [status, setStatus] = useState<string>('Idle');

  const updateHeaderFromTenant = () => {
    const tenant = getActiveTenant();
    if (tenant?.id) {
      setHeaderKey('X-Tenant-Id');
      setHeaderValue(tenant.id);
    } else if (tenant?.slug) {
      setHeaderKey('x-tenant-slug');
      setHeaderValue(tenant.slug);
    } else {
      setHeaderKey('X-Tenant-Id');
      setHeaderValue('');
    }
  };

  const handleFetch = async () => {
    setStatus('Fetching token...');
    let token = '';
    let apiStatus = '';

    try {
      const helpers: ClearcareAuthHelpers | undefined = (globalThis as any)
        ?.clearcareAuth;

      if (helpers?.getAccessToken) {
        const resolved = await helpers.getAccessToken();
        if (resolved) {
          token = resolved;
        }
      }
    } catch (error) {
      console.warn('[Swagger Helpers] Unable to obtain token from clearcareAuth:', error);
    }

    const tenant = getActiveTenant();
    try {
      const apiBase =
        process.env.NEXT_PUBLIC_API_BASE_URL ||
        process.env.NEXT_PUBLIC_API_URL ||
        'http://localhost:8000';

      const headers: Record<string, string> = {};
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
      if (tenant?.id) {
        headers['X-Tenant-Id'] = tenant.id;
      } else if (tenant?.slug) {
        headers['x-tenant-slug'] = tenant.slug;
      }

      const response = await fetch(`${apiBase}/dev/swagger-helpers`, {
        method: 'GET',
        headers,
        credentials: 'include',
      });

      if (response.ok) {
        const data = await response.json();
        if (typeof data?.bearer === 'string') {
          setBearerToken(data.bearer);
        } else {
          setBearerToken(token ? `Bearer ${token}` : '');
        }

        if (typeof data?.headerName === 'string') {
          setHeaderKey(data.headerName);
        }
        if (typeof data?.tenantHeader === 'string') {
          setHeaderValue(data.tenantHeader);
        } else {
          updateHeaderFromTenant();
        }

        apiStatus = data?.status || 'Values refreshed from API.';
      } else {
        console.warn('[Swagger Helpers] Backend responded with', response.status);
        setBearerToken(token ? `Bearer ${token}` : '');
        updateHeaderFromTenant();
        apiStatus = `Backend responded with ${response.status}`;
      }
    } catch (error) {
      console.error('[Swagger Helpers] Failed to reach backend helper:', error);
      setBearerToken(token ? `Bearer ${token}` : '');
      updateHeaderFromTenant();
      apiStatus = 'Backend helper unreachable; using local token.';
    }

    setStatus(apiStatus || (token ? 'Token ready' : 'No token available (are you signed in?)'));
  };

  const copyToClipboard = async (value: string, label: string) => {
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      setStatus(`${label} copied to clipboard`);
    } catch (error) {
      console.error('[Swagger Helpers] clipboard error:', error);
      setStatus(`Failed to copy ${label}`);
    }
  };

  return (
    <div className="min-h-screen bg-background py-12">
      <div className="container mx-auto max-w-3xl space-y-6 px-4">
        <Card>
          <CardHeader>
            <CardTitle>Swagger Helpers</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <p className="text-sm text-muted-foreground">
              Click the button below to pull the latest bearer token and tenant
              header from the running SPA session. Use the copy buttons to speed
              up Swagger authorization. Admin endpoints such as <code>/tenants</code>
              only require the bearer token; tenant headers are optional for
              tenant-scoped requests.
            </p>

            <Button onClick={handleFetch}>Refresh Token &amp; Headers</Button>

            <div className="space-y-2">
              <label className="text-sm font-medium">Bearer Token</label>
              <div className="flex gap-2">
                <Input
                  value={bearerToken}
                  readOnly
                  placeholder="Bearer ..."
                  className="font-mono text-xs"
                />
                <Button
                  type="button"
                  onClick={() => copyToClipboard(bearerToken, 'Bearer token')}
                  disabled={!bearerToken}
                >
                  Copy Bearer
                </Button>
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Tenant Header</label>
              <div className="flex gap-2">
                <Input
                  value={`${headerKey}: ${headerValue}`}
                  readOnly
                  placeholder="X-Tenant-Id: ..."
                  className="font-mono text-xs"
                />
                <Button
                  type="button"
                  onClick={() =>
                    copyToClipboard(
                      `${headerKey}: ${headerValue}`,
                      'Tenant header',
                    )
                  }
                  disabled={!headerValue}
                >
                  Copy Tenant Header
                </Button>
              </div>
            </div>

            <div className="rounded-md bg-muted p-4 text-sm leading-relaxed">
              <p className="font-semibold">Instructions</p>
              <ol className="mt-2 list-decimal space-y-1 pl-5">
                <li>Open Swagger UI (`http://localhost:8000/docs`).</li>
                <li>
                  Click <strong>Authorize</strong> and paste the Bearer token into
                  the value field.
                </li>
                <li>
                  Tenant-scoped APIs may still require an <code>X-Tenant-Id</code>.
                  Admin endpoints (like <code>/tenants</code>) rely solely on the
                  bearer token.
                </li>
              </ol>
            </div>

            <p className="text-xs text-muted-foreground">Status: {status}</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}


