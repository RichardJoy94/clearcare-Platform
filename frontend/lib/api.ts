/**
 * API client with tenant header injection and Auth0 token.
 */
import axios, { AxiosInstance } from 'axios';
import { getAccessTokenSafe } from '@/app/auth/client';
import { getActiveTenantId, clearActiveTenant } from './tenants';
import tenantStore from './tenantStore';

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://localhost:8000';

// Create axios instance
export const api: AxiosInstance = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

const TENANT_SCOPED_PATHS = [
  /^\/runs\b/,
  /^\/upload\b/,
  /^\/tenants\/resolve\b/,
  /^\/tenant-context\b/,
];

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly detail?: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export class ForbiddenError extends ApiError {
  readonly isRlsDenied: boolean;

  constructor(detail?: string) {
    const normalized = detail?.trim() || 'Admin access required';
    const isRlsDenied = normalized.toLowerCase().includes('rls denied');
    const message = isRlsDenied ? 'RLS denied (403)' : normalized;
    super(message, 403, detail ?? normalized);
    this.name = 'ForbiddenError';
    this.isRlsDenied = isRlsDenied;
  }
}

export class ConflictError extends ApiError {
  constructor(detail?: string) {
    const message = detail?.trim() || 'Slug already exists (409)';
    super(message, 409, detail ?? message);
    this.name = 'ConflictError';
  }
}

function normalizeError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    const response = error.response;
    const status = response?.status ?? 500;
    const detail =
      (response?.data as { detail?: string } | undefined)?.detail ||
      response?.statusText ||
      error.message;

    if (status === 403) {
      return new ForbiddenError(detail);
    }

    if (status === 409) {
      return new ConflictError(detail);
    }

    return new ApiError(detail || 'API request failed', status, detail);
  }

  return new ApiError('Unknown API error', 500);
}

// Request interceptor to inject tenant header and Auth0 token
api.interceptors.request.use(async (config) => {
  const token = await getAccessTokenSafe();
  config.headers = config.headers ?? {};

  if (token) {
    (config.headers as any).Authorization = `Bearer ${token}`;
  } else {
    delete (config.headers as any).Authorization;
  }

  const urlPath = (config.url || '').toString();
  const tenantScoped = TENANT_SCOPED_PATHS.some((pattern) => pattern.test(urlPath));

  if (tenantScoped) {
    const tenantId = getActiveTenantId();
    if (tenantId) {
      (config.headers as any)['X-Tenant-Id'] = tenantId;
    } else {
      delete (config.headers as any)['X-Tenant-Id'];
    }
  } else {
    delete (config.headers as any)['X-Tenant-Id'];
  }

  return config;
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Redirect to login on 401
      if (typeof window !== 'undefined') {
        console.warn('401 Unauthorized - redirecting to login');
        // You can trigger a login redirect here if needed
      }
    } else if (error.response?.status === 400 && 
               (error.response?.data?.detail?.includes('Missing tenant') ||
                error.response?.data?.detail?.includes('Tenant not found'))) {
      // Clear tenant storage on tenant-related errors
      console.warn('Tenant error - cleared tenant storage');
      clearActiveTenant();
    }
    return Promise.reject(error);
  }
);

// API helper functions
export const apiClient = {
  // Generic helpers
  async getJson(path: string, params?: any) {
    try {
      const { data } = await api.get(path, { params });
      return data;
    } catch (error) {
      throw normalizeError(error);
    }
  },
  
  async postJson(path: string, body: any) {
    try {
      const { data } = await api.post(path, body);
      return data;
    } catch (error) {
      throw normalizeError(error);
    }
  },
  
  async uploadFile(path: string, file: File) {
    const formData = new FormData();
    formData.append('file', file);
    
    const tenant = tenantStore.getActiveTenant();
    if (!tenant?.id) {
      throw new Error('Tenant ID not available. Select a tenant first.');
    }

    const tenantJson = JSON.stringify({ tenant_id: tenant.id });
    formData.append('tenant_json', tenantJson);
    
    try {
      const { data } = await api.post(path, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return data;
    } catch (error) {
      throw normalizeError(error);
    }
  },

  // Health check
  async healthCheck() {
    return this.getJson('/healthz');
  },
  
  // Auth
  async getMe() {
    return this.getJson('/me');
  },
  
  // Uploads
  async uploadFileToAPI(file: File) {
    return this.uploadFile('/upload', file);
  },
  
  // Presigned uploads
  async getPresignedUploadUrl(request: {
    filename: string;
    content_type: string;
    file_size?: number;
  }) {
    return this.postJson('/upload/presigned', request);
  },
  
  async completePresignedUpload(request: {
    s3_key: string;
    checksum?: string;
  }) {
    return this.postJson('/upload/complete', request);
  },
  
  // Validation
  async triggerValidation(runId: string) {
    return this.postJson('/validate/file', { run_id: runId });
  },
  
  // Runs
  async getRuns(page = 1, pageSize = 20, statusFilter?: string) {
    const params: any = { page, page_size: pageSize };
    if (statusFilter) params.status_filter = statusFilter;
    return this.getJson('/runs', params);
  },
  
  async getRunDetail(runId: string) {
    return this.getJson(`/runs/${runId}`);
  },
  
  async getRunValidation(runId: string) {
    return this.getJson(`/runs/${runId}/validation`);
  },
  
  async generateEvidencePack(runId: string) {
    const response = await api.get(`/generate_evidence_pack/${runId}`, {
      responseType: 'blob',
    });
    return response.data;
  },
  
  async getKPIStats() {
    return this.getJson('/runs/stats/kpi');
  },
  
  // Tenants (admin only)
  async getTenants(params?: any) {
    return this.getJson('/tenants', params);
  },
  
  async createTenant(tenant: any) {
    return this.postJson('/tenants', tenant);
  },
};

export default api;

