/**
 * Tenant management utilities.
 */
import tenantStore from './tenantStore';

const STORAGE_KEY = 'clearcare_tenant';
export const TENANT_EVENT_NAME = 'clearcare-tenant-changed';

const isBrowser = typeof window !== 'undefined';

export type StoredTenant = {
  id: string | null;
  slug: string | null;
  name: string | null;
};

let cachedTenant: StoredTenant | null = null;

const readTenantFromStorage = (): StoredTenant | null => {
  if (!isBrowser) return null;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return {
      id: parsed?.id ?? null,
      slug: parsed?.slug ?? null,
      name: parsed?.name ?? null,
    };
  } catch (error) {
    console.warn('[tenants] Failed to read tenant from storage', error);
    return null;
  }
};

const broadcastTenantChange = (tenant: StoredTenant | null) => {
  if (!isBrowser) return;
  window.dispatchEvent(new CustomEvent(TENANT_EVENT_NAME, { detail: tenant ?? null }));
};

const syncCachedTenant = (tenant: StoredTenant | null) => {
  cachedTenant = tenant
    ? {
        id: tenant.id ?? null,
        slug: tenant.slug ?? null,
        name: tenant.name ?? null,
      }
    : null;
};

type ApiModule = typeof import('./api');

let apiModulePromise: Promise<ApiModule> | null = null;

const loadApiModule = async (): Promise<ApiModule> => {
  if (!apiModulePromise) {
    apiModulePromise = import('./api');
  }
  return apiModulePromise;
};

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  plan_tier: string;
  created_at: string;
  updated_at: string;
}

export interface TenantListResponse {
  items: Tenant[];
  total: number;
}

export const getActiveTenant = (): StoredTenant | null => {
  if (cachedTenant) return cachedTenant;
  const stored = readTenantFromStorage();
  const tenantState = tenantStore.getActiveTenant();

  const merged: StoredTenant = {
    id: tenantState.id ?? stored?.id ?? null,
    slug: tenantState.slug ?? stored?.slug ?? null,
    name: stored?.name ?? null,
  };

  if (!merged.id && !merged.slug && !merged.name) {
    syncCachedTenant(null);
    return null;
  }

  syncCachedTenant(merged);
  return merged;
};

export const getActiveTenantId = (): string | null => {
  return getActiveTenant()?.id ?? null;
};

export const setActiveTenant = (tenant: StoredTenant) => {
  syncCachedTenant(tenant);
  tenantStore.setActiveTenant(tenant);
  broadcastTenantChange(tenant);
};

export const clearActiveTenant = () => {
  syncCachedTenant(null);
  tenantStore.setActiveTenant({ id: null, slug: null, name: null });
  broadcastTenantChange(null);
};

export async function searchTenants(
  query: string,
): Promise<TenantListResponse> {
  const { apiClient } = await loadApiModule();
  return apiClient.getTenants({ search: query });
}

export async function resolveTenant(identifier: string): Promise<Tenant> {
  const { default: api } = await loadApiModule();
  const { data } = await api.get(
    `/tenants/resolve/${encodeURIComponent(identifier)}`,
  );
  return data;
}

export async function createTenant(
  data: TenantCreateRequest,
): Promise<Tenant> {
  const { default: api } = await loadApiModule();
  const { data: tenant } = await api.post('/tenants', data);
  setActiveTenant({
    id: tenant.id ?? null,
    slug: tenant.slug ?? null,
    name: tenant.name ?? null,
  });
  return tenant;
}

export { tenantStore };

export async function updateTenant(
  tenantId: string,
  data: TenantUpdateRequest,
): Promise<Tenant> {
  const { default: api } = await loadApiModule();
  const { data: tenant } = await api.patch(`/tenants/${tenantId}`, data);
  return tenant;
}

export async function seedTenant(): Promise<Tenant> {
  const { default: api } = await loadApiModule();
  const { data } = await api.post('/tenants/seed');
  return data;
}

export async function getTenantContext(): Promise<{
  ok: boolean;
  tenant?: {
    id: string;
    slug: string;
    name: string;
  };
  reason?: string;
}> {
  const { default: api } = await loadApiModule();
  const { data } = await api.get('/tenant-context');
  return data;
}

export async function fetchFirstTenant(): Promise<Tenant | null> {
  const { apiClient } = await loadApiModule();
  const response = await apiClient.getTenants({ limit: 1 });
  return response.items?.[0] ?? null;
}

export interface TenantCreateRequest {
  name: string;
  slug?: string;
  s3_bucket: string;
  plan_tier?: string;
}

export interface TenantUpdateRequest {
  name?: string;
  plan_tier?: string;
}

export async function copyToClipboard(text: string): Promise<void> {
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(text);
  } else {
    const textArea = document.createElement('textarea');
    textArea.value = text;
    document.body.appendChild(textArea);
    textArea.select();
    document.execCommand('copy');
    document.body.removeChild(textArea);
  }
}

