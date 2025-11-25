/**
 * Dashboard page with tenant selector and integrated upload form.
 */
'use client';

import { useState, useEffect } from 'react';
import { apiClient, ApiError, ConflictError, ForbiddenError } from '@/lib/api';
import { isAuthenticated, getAccessTokenSafe, handleRedirectIfNeeded } from '@/app/auth/client';
import {
  searchTenants,
  createTenant,
  seedTenant,
  fetchFirstTenant,
  resolveTenant,
  copyToClipboard,
  setActiveTenant,
  getActiveTenant,
  getActiveTenantId,
  TENANT_EVENT_NAME,
  type Tenant,
} from '@/lib/tenants';
import { useToast } from '@/lib/use-toast';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { 
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { 
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { 
  Upload as UploadIcon, 
  CheckCircle, 
  AlertCircle,
  Clock,
  FileText,
  Activity,
  ExternalLink,
  Search,
  Plus,
  Building2
} from 'lucide-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';

interface ValidationResult {
  ok: boolean;
  summary: {
    file_id: string;
    run_id: string | null;
    profile: string | null;
    header_row: number | null;
    headers_detected: string[];
    records_checked: number;
    errors: number;
    warnings: number;
  };
  issues: Array<{
    level: string;
    code: string;
    message: string;
    row: number | null;
    field: string | null;
    expected: string | null;
    actual: string | null;
  }>;
}

interface UploadResult {
  file_id: string;
  run_id: string;
  message: string;
}

export default function DashboardPage() {
  const router = useRouter();
  const { toast } = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);
  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recentRuns, setRecentRuns] = useState<any[]>([]);
  const [mounted, setMounted] = useState(false);
  const [activeTenant, setActiveTenantState] = useState<{
    id: string | null;
    slug: string | null;
    name: string | null;
  }>({
    id: initialTenant?.id ?? null,
    slug: initialTenant?.slug ?? null,
    name: initialTenant?.name ?? null,
  });
  const initialTenant = getActiveTenant();
  const [tenantDetails, setTenantDetails] = useState<{ name: string | null; slug: string | null }>({
    name: initialTenant?.name ?? null,
    slug: initialTenant?.slug ?? null,
  });
  // Tenant selector state
  const [showTenantSelector, setShowTenantSelector] = useState(false);

  useEffect(() => {
    if (!showTenantSelector) return;
    const current = getActiveTenant();
    if (current.slug) {
      setSearchQuery(current.slug);
    } else if (current.id) {
      setSearchQuery(current.id);
    }

    let cancelled = false;
    const fetchTenants = async () => {
      setLoadingTenants(true);
      setSearchResults([]);
      try {
        const data = await apiClient.getTenants({ limit: 25 });
        if (!cancelled) {
          setSearchResults(data.items);
        }
      } catch (error) {
        if (cancelled) return;
        console.error('[Dashboard] Failed to load tenants:', error);
        if (error instanceof ForbiddenError) {
          toast({
            title: error.isRlsDenied ? 'RLS denied (403)' : 'Admin permissions required',
            description: error.isRlsDenied
              ? `PostgreSQL RLS blocked access. Review ${debugUrl} for diagnostics.`
              : 'Tenant management requires admin privileges or DEV_BYPASS_AUTH=true.',
            variant: 'destructive',
          });
          setShowTenantSelector(false);
        } else if (error instanceof ApiError && error.status >= 500) {
          toast({
            title: 'Server error',
            description: `Server error. See ${debugUrl}.`,
            variant: 'destructive',
          });
        } else if (error instanceof ApiError) {
          toast({
            title: 'Unable to load tenants',
            description: error.detail || 'Unexpected error loading tenants.',
            variant: 'destructive',
          });
        } else {
          toast({
            title: 'Unable to load tenants',
            description: 'Unexpected error loading tenants.',
            variant: 'destructive',
          });
        }
      } finally {
        if (!cancelled) {
          setLoadingTenants(false);
        }
      }
    };

    fetchTenants();
    return () => {
      cancelled = true;
    };
  }, [showTenantSelector, toast]);
  const [showCreateTenant, setShowCreateTenant] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<Tenant[]>([]);
  const [searching, setSearching] = useState(false);
  const [loadingTenants, setLoadingTenants] = useState(false);
  const [newTenantName, setNewTenantName] = useState('');
  const [newTenantSlug, setNewTenantSlug] = useState('');
  const [newTenantPlan, setNewTenantPlan] = useState('trial');
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [developerInfo, setDeveloperInfo] = useState({
    bearerPreview: '',
    bearerValue: '',
    tenantId: '',
  });
  const [developerStatus, setDeveloperStatus] = useState<string | null>(null);

const apiBaseUrl =
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  'http://localhost:8000';
const debugUrl = `${apiBaseUrl}/__debug/tenants/status`;
  
  // Create tenant form state
  
  // Create tenant form state

  useEffect(() => {
    let cancelled = false;
    (async () => {
      await handleRedirectIfNeeded();
      if (!cancelled) {
        setMounted(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!mounted) {
      return;
    }

    const syncTenant = () => {
      const t = getActiveTenant();
      setActiveTenantState({
        id: t?.id ?? null,
        slug: t?.slug ?? null,
        name: t?.name ?? null,
      });
    };

    syncTenant();
    window.addEventListener(TENANT_EVENT_NAME, syncTenant as EventListener);
    return () => {
      window.removeEventListener(TENANT_EVENT_NAME, syncTenant as EventListener);
    };
  }, [mounted]);

  useEffect(() => {
    if (!mounted) {
      return;
    }

    setDeveloperInfo((prev) => ({
      ...prev,
      tenantId: getActiveTenantId() ?? '',
    }));
  }, [activeTenant.id, mounted]);

  useEffect(() => {
    if (!mounted) {
      return;
    }

    let cancelled = false;
    const identifier = activeTenant.id ?? activeTenant.slug;

    const hydrate = async () => {
      if (!identifier) {
        if (!cancelled) {
          setTenantDetails({ name: null, slug: null });
        }
        return;
      }

      try {
        const tenant = await resolveTenant(identifier);
        if (!cancelled) {
          setTenantDetails({ name: tenant.name, slug: tenant.slug });
        }
      } catch (error) {
        console.warn('[Dashboard] Failed to resolve tenant details', error);
        if (!cancelled) {
          setTenantDetails({ name: null, slug: activeTenant.slug });
        }
      }
    };

    hydrate();

    return () => {
      cancelled = true;
    };
  }, [activeTenant.id, activeTenant.slug, mounted]);

  // Load recent runs when tenant is available AND user is authenticated
  useEffect(() => {
    if (!mounted) {
      return;
    }

    const checkAuthAndLoad = async () => {
      try {
        // Wait a bit for Auth0 client to initialize after page refresh
        await new Promise(resolve => setTimeout(resolve, 100));
        
        const authenticated = await isAuthenticated();
        if (authenticated && activeTenant?.id) {
          const token = await getAccessTokenSafe();
          if (token) {
            loadRecentRuns();
          } else {
            console.warn('[Dashboard] No token available, skipping runs load');
            setRecentRuns([]);
          }
        } else {
        console.debug('[Dashboard] Skipping runs load - not authenticated or no tenant');
          setRecentRuns([]);
        }
      } catch (error) {
        console.error('[Dashboard] Error checking auth:', error);
        setRecentRuns([]);
      }
    };
    checkAuthAndLoad();
  }, [activeTenant?.id, mounted]);

  const loadRecentRuns = async () => {
    if (!mounted) {
      return;
    }

    const tenantId = getActiveTenantId();
    if (!tenantId) {
      setRecentRuns([]);
      return;
    }

    try {
      const authenticated = await isAuthenticated();
      if (!authenticated) {
        console.warn('[Dashboard] Not authenticated, skipping runs load');
        return;
      }

      const data = await apiClient.getRuns(1, 5);
      setRecentRuns(data.items || []);
    } catch (error: unknown) {
      if (error instanceof ForbiddenError) {
        toast({
          title: error.isRlsDenied ? 'RLS denied (403)' : 'Admin permissions required',
          description: error.isRlsDenied
            ? `PostgreSQL RLS blocked access. Review ${debugUrl} for diagnostics.`
            : 'Tenant management requires admin privileges or DEV_BYPASS_AUTH=true.',
          variant: 'destructive',
        });
      } else if (error instanceof ApiError && error.status === 401) {
        console.debug('[Dashboard] 401 on runs load - user not authenticated');
      } else if (error instanceof ApiError && error.status >= 500) {
        toast({
          title: 'Server error',
          description: `Server error. See ${debugUrl}.`,
          variant: 'destructive',
        });
      } else if (error instanceof ApiError) {
        toast({
          title: 'Failed to load recent runs',
          description: error.detail || 'Unexpected error loading runs. Please try again.',
          variant: 'destructive',
        });
      } else {
        console.error('Failed to load recent runs:', error);
      }
      setRecentRuns([]);
    }
  };

  const handleSearchTenants = async () => {
    if (!searchQuery.trim()) return;
    
    setSearching(true);
    try {
      const results = await searchTenants(searchQuery);
      setSearchResults(results.items);
    } catch (error: unknown) {
      console.error('Failed to search tenants:', error);
      if (error instanceof ForbiddenError) {
        toast({
        title: error.isRlsDenied ? 'RLS denied (403)' : 'Admin permissions required',
        description: error.isRlsDenied
          ? `PostgreSQL RLS blocked access. Review ${debugUrl} for diagnostics.`
          : 'Please sign in with an admin account to search tenants.',
          variant: 'destructive',
        });
        setShowTenantSelector(false);
    } else if (error instanceof ApiError && error.status >= 500) {
      toast({
        title: 'Server error',
        description: `Server error. See ${debugUrl}.`,
        variant: 'destructive',
      });
      } else if (error instanceof ApiError) {
        toast({
          title: 'Search Failed',
          description: error.detail || 'Failed to search tenants. Please try again.',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Search Failed',
          description: 'Failed to search tenants. Please try again.',
          variant: 'destructive',
        });
      }
    } finally {
      setSearching(false);
    }
  };

  const handleSelectTenant = async (tenant: Tenant) => {
    setActiveTenant({
      id: tenant.id ?? null,
      slug: tenant.slug ?? null,
      name: tenant.name ?? null,
    });
    setActiveTenantState({ id: tenant.id ?? null, slug: tenant.slug ?? null, name: tenant.name ?? null });
    setTenantDetails({ name: tenant.name, slug: tenant.slug });
    setShowTenantSelector(false);
    setSearchQuery('');
    setSearchResults([]);
    toast({
      title: 'Tenant Selected',
      description: `Using tenant: ${tenant.name}`,
    });
    setTimeout(() => {
      router.refresh();
      loadRecentRuns();
    }, 0);
  };

  const slugify = (value: string) => {
    return value
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  };

  const handleCreateTenant = async () => {
    if (!newTenantName.trim()) return;
    
    setCreating(true);
    setCreateError(null);
    const slugValueCandidate = newTenantSlug?.trim() ? slugify(newTenantSlug) : slugify(newTenantName);
    const slugValue = slugValueCandidate || 'tenant';

    try {
      const tenantData = {
        name: newTenantName,
        slug: slugValue,
        s3_bucket: 'clearcarehq',
        plan_tier: newTenantPlan,
      };
      
      const tenant = await createTenant(tenantData);
      setActiveTenantState({ id: tenant.id ?? null, slug: tenant.slug ?? null, name: tenant.name ?? null });
      setTenantDetails({ name: tenant.name, slug: tenant.slug });
      setShowCreateTenant(false);
      setNewTenantName('');
      setNewTenantSlug('');
      setNewTenantPlan('trial');
      
      // Copy tenant ID to clipboard
      await copyToClipboard(tenant.id);
      
      toast({
        title: "Tenant Created",
        description: `Tenant '${tenant.name}' created. ID copied to clipboard.`,
      });
      setTimeout(() => {
        router.refresh();
        loadRecentRuns();
      }, 0);
    } catch (err: any) {
      console.error('Failed to create tenant:', err);
      if (err instanceof ConflictError) {
        setCreateError('Slug already exists (409).');
        toast({
          title: 'Slug already exists (409)',
          description: 'Choose a different slug or adjust the tenant name.',
          variant: 'destructive',
        });
      } else if (err instanceof ApiError && err.status >= 500) {
        toast({
          title: "Server error",
          description: `Server error. See ${debugUrl}.`,
          variant: "destructive",
        });
      } else if (err instanceof ApiError) {
        toast({
          title: "Creation Failed",
          description: err.detail || "Failed to create tenant. Please try again.",
          variant: "destructive",
        });
      } else {
        toast({
          title: "Creation Failed",
          description: "Failed to create tenant. Please try again.",
          variant: "destructive",
        });
      }
    } finally {
      setCreating(false);
    }
  };

  const handleSeedTenant = async () => {
    setCreating(true);
    try {
      const tenant = await seedTenant();
      setActiveTenantState({ id: tenant.id ?? null, slug: tenant.slug ?? null, name: tenant.name ?? null });
      setTenantDetails({ name: tenant.name, slug: tenant.slug });
      setActiveTenant({
        id: tenant.id ?? null,
        slug: tenant.slug ?? null,
        name: tenant.name ?? null,
      });
      setShowCreateTenant(false);
      
      toast({
        title: "Demo Tenant Created",
        description: `Demo tenant '${tenant.name}' is ready to use.`,
      });
      setTimeout(() => {
        router.refresh();
        loadRecentRuns();
      }, 0);
    } catch (err: any) {
      console.error('Failed to seed tenant:', err);
      if (err instanceof ApiError && err.status >= 500) {
        toast({
          title: "Server error",
          description: `Server error. See ${debugUrl}.`,
          variant: 'destructive',
        });
      } else if (err instanceof ApiError) {
        toast({
          title: "Seeding Failed",
          description: err.detail || "Failed to create demo tenant. Please try again.",
          variant: 'destructive',
        });
      } else {
        toast({
          title: "Seeding Failed",
          description: "Failed to create demo tenant. Please try again.",
          variant: 'destructive',
        });
      }
    } finally {
      setCreating(false);
    }
  };

  const handleUseExistingTenant = async () => {
    try {
      const tenant = await fetchFirstTenant();
      if (!tenant) {
        toast({
          title: 'No tenants found',
          description: 'Create a tenant first or sign in with access.',
          variant: 'destructive',
        });
        return;
      }
      setActiveTenantState({ id: tenant.id ?? null, slug: tenant.slug ?? null, name: tenant.name ?? null });
      setTenantDetails({ name: tenant.name, slug: tenant.slug });
      setActiveTenant({
        id: tenant.id ?? null,
        slug: tenant.slug ?? null,
        name: tenant.name ?? null,
      });
      toast({
        title: 'Tenant Selected',
        description: `Using tenant: ${tenant.name}`,
      });
      router.refresh();
      loadRecentRuns();
    } catch (error: unknown) {
      console.error('Failed to fetch existing tenant:', error);
      if (error instanceof ForbiddenError) {
        toast({
        title: error.isRlsDenied ? 'RLS denied (403)' : 'Admin permissions required',
        description: error.isRlsDenied
          ? `PostgreSQL RLS blocked access. Review ${debugUrl} for diagnostics.`
          : 'Select tenants requires admin access.',
          variant: 'destructive',
        });
    } else if (error instanceof ApiError && error.status >= 500) {
      toast({
        title: 'Server error',
        description: `Server error. See ${debugUrl}.`,
        variant: 'destructive',
      });
      } else if (error instanceof ApiError) {
        toast({
          title: 'Unable to fetch tenants',
          description: error.detail || 'Please try again or sign in again.',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Unable to fetch tenants',
          description: 'Please try again or sign in again.',
          variant: 'destructive',
        });
      }
    }
  };

  const handleCopyDevValue = async (label: string, value: string) => {
    if (!value) return;
    try {
      await copyToClipboard(value);
      toast({
        title: `${label} copied`,
        description: value.substring(0, 24) + (value.length > 24 ? '...' : ''),
      });
    } catch (error) {
      console.error('Failed to copy value:', error);
      toast({
        title: 'Copy failed',
        description: 'Unable to copy to clipboard in this browser context.',
        variant: 'destructive',
      });
    }
  };

  const refreshDeveloperPanel = async () => {
    try {
      setDeveloperStatus('Refreshing...');
      const token = await getAccessTokenSafe();
      const bearerValue = token ? `Bearer ${token}` : '';
      const preview = bearerValue ? `${bearerValue.substring(0, 20)}...` : '';
      setDeveloperInfo({
        bearerPreview: preview,
        bearerValue,
        tenantId: getActiveTenantId() ?? '',
      });
      if (token) {
        setDeveloperStatus('Updated');
        toast({
          title: 'Token refreshed',
          description: 'Authorization header will include the new token.',
        });
      } else {
        setDeveloperStatus('No active token');
        toast({
          title: 'No active token (unauthenticated)',
          description: 'Continuing without Authorization header.',
        });
        console.debug('[Dashboard] No active token during refresh');
      }
    } catch (error) {
      console.error('Failed to refresh developer info:', error);
      setDeveloperStatus('Failed to refresh');
      toast({
        title: 'Unable to refresh bearer token',
        description: 'Ensure you are signed in.',
        variant: 'destructive',
      });
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please choose a file to upload.');
      return;
    }

    if (!activeTenant?.id) {
      toast({
        title: 'Select a tenant',
        description: 'Choose a tenant before uploading files.',
        variant: 'destructive',
      });
      setError('Please select a tenant first.');
      return;
    }

    setLoading(true);
    setError(null);
    setUploadResult(null);
    setValidationResult(null);

    try {
      // Upload file
      console.log('Uploading file...');
      const uploadData = await apiClient.uploadFileToAPI(file);
      setUploadResult(uploadData);

      // Trigger validation
      if (uploadData.file_id) {
        console.log('Triggering validation...');
        const validationData = await apiClient.postJson('/validate/file', {
          file_id: uploadData.file_id,
          options: {
            profile_hint: "cms_csv_tall",
            strict: true
          }
        });
        setValidationResult(validationData);
      }

      // Reload recent runs
      await loadRecentRuns();

    } catch (err: any) {
      console.error('Upload/validation error:', err);
      const errorMessage = err.response?.data?.detail 
        ? (Array.isArray(err.response.data.detail) 
            ? err.response.data.detail.map((e: any) => e.msg || e.message || JSON.stringify(e)).join(', ')
            : err.response.data.detail)
        : 'Upload/validation failed. Please try again.';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0] || null;
    setFile(selectedFile);
  };

  const getStatusBadge = (status: string) => {
    const variants = {
      uploaded: 'secondary',
      validating: 'outline',
      succeeded: 'default',
      failed: 'destructive',
    } as const;

    return (
      <Badge variant={variants[status as keyof typeof variants] || 'secondary'}>
        {status}
      </Badge>
    );
  };

  const getIssueLevelIcon = (level: string) => {
    switch (level) {
      case 'error':
        return <AlertCircle className="h-4 w-4 text-red-500" />;
      case 'warning':
        return <AlertCircle className="h-4 w-4 text-yellow-500" />;
      case 'info':
        return <Activity className="h-4 w-4 text-blue-500" />;
      default:
        return <Activity className="h-4 w-4 text-gray-500" />;
    }
  };

  if (!mounted) {
    return <DashboardSkeleton />;
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold">ClearCare Dashboard</h1>
          <p className="text-muted-foreground">
            Upload and validate healthcare data files
          </p>
        </div>
      </div>

      {process.env.NODE_ENV !== 'production' && (
        <Card>
          <CardHeader>
            <CardTitle>Developer Helpers</CardTitle>
            <CardDescription>Quick access to bearer tokens and tenant diagnostics.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center gap-2">
              <Button type="button" variant="outline" size="sm" onClick={refreshDeveloperPanel}>
                Refresh
              </Button>
              <span className="text-xs text-muted-foreground">
                {developerStatus || 'Idle'}
              </span>
            </div>
            <div className="space-y-2">
              <Label>Bearer Preview</Label>
              <div className="flex gap-2">
                <Input
                  readOnly
                  value={developerInfo.bearerPreview || '—'}
                  className="font-mono text-xs"
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => handleCopyDevValue('Bearer token', developerInfo.bearerValue)}
                  disabled={!developerInfo.bearerValue}
                >
                  Copy
                </Button>
              </div>
            </div>
            <div className="space-y-2">
              <Label>X-Tenant-Id</Label>
              <div className="flex gap-2">
                <Input
                  readOnly
                  value={developerInfo.tenantId || '—'}
                  className="font-mono text-xs"
                />
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    handleCopyDevValue(
                      'Tenant header',
                      developerInfo.tenantId ? `X-Tenant-Id: ${developerInfo.tenantId}` : '',
                    )
                  }
                  disabled={!developerInfo.tenantId}
                >
                  Copy
                </Button>
              </div>
            </div>
            <div className="space-y-1">
              <Label>Diagnostics</Label>
              <div className="flex items-center gap-2 text-sm">
                <Link href={debugUrl} className="text-primary underline" target="_blank">
                  /__debug/tenants/status
                </Link>
                <span className="text-xs text-muted-foreground">(requires API auth)</span>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Tenant Selection */}
      <Card>
        <CardHeader>
          <CardTitle>Tenant Selection</CardTitle>
          <CardDescription>
            Select or create a tenant to access the platform
          </CardDescription>
        </CardHeader>
        <CardContent>
          {activeTenant?.id ? (
            <div className="flex items-center justify-between p-4 bg-green-50 border border-green-200 rounded-lg">
              <div className="flex items-center space-x-3">
                <Building2 className="h-5 w-5 text-green-600" />
                <div>
                  <p className="font-medium text-green-800">{tenantDetails.name || 'Unknown Tenant'}</p>
                  <p className="text-sm text-green-600">Slug: {tenantDetails.slug || 'N/A'}</p>
                  <p className="text-xs text-gray-500">ID: {activeTenant.id}</p>
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                type="button"
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  setShowTenantSelector(true);
                }}
              >
                Change
              </Button>
            </div>
          ) : (
            <div className="text-center py-8">
              <Building2 className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
              <h3 className="text-lg font-medium mb-2">No Tenant Selected</h3>
              <p className="text-muted-foreground mb-4">
                Select or create a tenant to continue
              </p>
              <div className="flex gap-2 justify-center">
                <Button variant="outline" onClick={handleUseExistingTenant}>
                  <Search className="h-4 w-4 mr-2" />
                  Use Existing
                </Button>

                <Button
                  variant="outline"
                  onClick={() => {
                    setShowTenantSelector(true);
                  }}
                >
                  Browse Tenants
                </Button>

              </div>
            </div>
          )}
          
          {/* Always render tenant selector dialog - works for both "Change" and "Use Existing" buttons */}
          <Dialog
            open={showTenantSelector}
            onOpenChange={(open) => {
              setShowTenantSelector(open);
            }}
          >
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>Select Tenant</DialogTitle>
                <DialogDescription>
                  Search for an existing tenant to use
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div className="flex flex-wrap gap-2">
                  <Input
                    placeholder="Search by name or slug..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSearchTenants()}
                  />
                  <Button onClick={handleSearchTenants} disabled={searching}>
                    <Search className="h-4 w-4" />
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setShowCreateTenant(true);
                      setCreateError(null);
                    }}
                  >
                    <Plus className="h-4 w-4 mr-2" />
                    Create Tenant
                  </Button>
                </div>
                {loadingTenants && (
                  <p className="text-sm text-muted-foreground">Loading tenants...</p>
                )}
                {searchResults.length > 0 && (
                  <div className="max-h-60 overflow-y-auto">
                    <Table>
                      <TableHeader>
                        <TableRow>
                          <TableHead>Name</TableHead>
                          <TableHead>Slug</TableHead>
                          <TableHead>Plan</TableHead>
                          <TableHead>Action</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {searchResults.map((tenant) => (
                          <TableRow key={tenant.id}>
                            <TableCell className="font-medium">{tenant.name}</TableCell>
                            <TableCell>{tenant.slug}</TableCell>
                            <TableCell>
                              <Badge variant="outline">{tenant.plan_tier}</Badge>
                            </TableCell>
                            <TableCell>
                              <Button 
                                size="sm" 
                                onClick={() => handleSelectTenant(tenant)}
                              >
                                Use
                              </Button>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                )}
              </div>
            </DialogContent>
          </Dialog>
        </CardContent>
      </Card>

      <Dialog
        open={showCreateTenant}
        onOpenChange={(open) => {
          setShowCreateTenant(open);
          if (!open) {
            setCreateError(null);
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Create New Tenant</DialogTitle>
            <DialogDescription>
              Create a new tenant for your organization
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label htmlFor="tenant-name">Tenant Name</Label>
              <Input
                id="tenant-name"
                value={newTenantName}
                onChange={(e) => {
                  setNewTenantName(e.target.value);
                  setCreateError(null);
                }}
                onBlur={() => {
                  if (!newTenantSlug.trim() && newTenantName.trim()) {
                    setNewTenantSlug(slugify(newTenantName));
                  }
                }}
                placeholder="Enter tenant name"
              />
            </div>
            <div>
              <Label htmlFor="tenant-slug">Slug (optional)</Label>
              <Input
                id="tenant-slug"
                value={newTenantSlug}
                onChange={(e) => {
                  const value = e.target.value;
                  setNewTenantSlug(value ? slugify(value) : '');
                  setCreateError(null);
                }}
                onBlur={() => {
                  if (newTenantSlug.trim()) {
                    setNewTenantSlug(slugify(newTenantSlug));
                  }
                }}
                placeholder="Auto-generated from name if empty"
              />
              {createError && (
                <p className="mt-1 text-sm text-destructive">{createError}</p>
              )}
            </div>
            <div>
              <Label htmlFor="tenant-plan">Plan Tier</Label>
              <Select value={newTenantPlan} onValueChange={setNewTenantPlan}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="trial">Trial</SelectItem>
                  <SelectItem value="basic">Basic</SelectItem>
                  <SelectItem value="premium">Premium</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex gap-2">
              <Button
                onClick={handleCreateTenant}
                disabled={creating || !newTenantName.trim()}
                className="flex-1"
              >
                {creating ? (
                  <>
                    <Clock className="h-4 w-4 mr-2 animate-spin" />
                    Creating...
                  </>
                ) : (
                  'Create Tenant'
                )}
              </Button>
              <Button
                variant="outline"
                onClick={handleSeedTenant}
                disabled={creating}
              >
                Demo Tenant
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Upload Form */}
      {activeTenant?.id && (
        <Card>
          <CardHeader>
            <CardTitle>Upload & Validate File</CardTitle>
            <CardDescription>
              Upload a CSV file for compliance validation
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="file-upload">Select File</Label>
              <Input
                id="file-upload"
                type="file"
                accept=".csv"
                onChange={handleFileChange}
                className="mt-1"
                disabled={loading}
              />
            </div>

            <Button
              onClick={handleUpload}
              disabled={loading || !file}
              className="w-full"
            >
              {loading ? (
                <>
                  <Clock className="h-4 w-4 mr-2 animate-spin" />
                  Processing...
                </>
              ) : (
                <>
                  <UploadIcon className="h-4 w-4 mr-2" />
                  Upload & Validate
                </>
              )}
            </Button>

            {error && (
              <div className="bg-red-50 border border-red-200 rounded p-3 text-sm text-red-700">
                <div className="flex items-center space-x-2">
                  <AlertCircle className="h-4 w-4" />
                  <span className="font-medium">Error:</span>
                  <span>{error}</span>
                </div>
              </div>
            )}

            {uploadResult && (
              <div className="bg-blue-50 border border-blue-200 rounded p-3 text-sm">
                <div className="flex items-center space-x-2 mb-2">
                  <CheckCircle className="h-4 w-4 text-blue-600" />
                  <span className="font-medium text-blue-800">Upload Successful!</span>
                </div>
                <div className="text-blue-700">
                  <p><strong>File ID:</strong> {uploadResult.file_id}</p>
                  <p><strong>Run ID:</strong> {uploadResult.run_id}</p>
                  <p><strong>Message:</strong> {uploadResult.message}</p>
                </div>
              </div>
            )}

            {validationResult && (
              <div className="bg-green-50 border border-green-200 rounded p-3 text-sm">
                <div className="flex items-center space-x-2 mb-3">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <span className="font-medium text-green-800">Validation Complete</span>
                  <Badge variant={validationResult.ok ? "default" : "destructive"}>
                    {validationResult.ok ? "PASSED" : "FAILED"}
                  </Badge>
                </div>
                
                <div className="space-y-3">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="font-medium">Profile:</span> {validationResult.summary.profile || 'Unknown'}
                    </div>
                    <div>
                      <span className="font-medium">Records:</span> {validationResult.summary.records_checked}
                    </div>
                    <div>
                      <span className="font-medium">Errors:</span> {validationResult.summary.errors}
                    </div>
                    <div>
                      <span className="font-medium">Warnings:</span> {validationResult.summary.warnings}
                    </div>
                  </div>

                  {validationResult.issues.length > 0 && (
                    <div>
                      <h4 className="font-medium text-green-800 mb-2">Issues Found:</h4>
                      <div className="space-y-2">
                        {validationResult.issues.map((issue, index) => (
                          <div key={index} className="flex items-start space-x-2 text-sm">
                            {getIssueLevelIcon(issue.level)}
                            <div className="flex-1">
                              <span className="font-medium">{issue.code}:</span> {issue.message}
                              {issue.row && <span className="text-gray-600"> (Row {issue.row})</span>}
                              {issue.field && <span className="text-gray-600"> - Field: {issue.field}</span>}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Recent Runs */}
      {activeTenant?.id && (
        <Card>
          <CardHeader>
            <CardTitle>Recent Validation Runs</CardTitle>
            <CardDescription>
              Your latest validation runs and their status
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recentRuns.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>No validation runs yet</p>
                <p className="text-sm">Upload a file to get started</p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Filename</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Created</TableHead>
                    <TableHead>Results</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {recentRuns.map((run) => (
                    <TableRow key={run.id}>
                      <TableCell className="font-medium">{run.filename}</TableCell>
                      <TableCell>{getStatusBadge(run.status)}</TableCell>
                      <TableCell>
                        {new Date(run.created_at).toLocaleString()}
                      </TableCell>
                      <TableCell>
                        {run.status === 'succeeded' ? (
                          <Badge variant="default">Passed</Badge>
                        ) : run.status === 'failed' ? (
                          <Badge variant="destructive">Failed</Badge>
                        ) : (
                          <Badge variant="outline">Pending</Badge>
                        )}
                      </TableCell>
                      <TableCell>
                        <Link href={`/runs/${run.id}`}>
                          <Button variant="outline" size="sm">
                            <ExternalLink className="h-4 w-4 mr-1" />
                            View Details
                          </Button>
                        </Link>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

const DashboardSkeleton = () => (
  <div className="space-y-6" aria-hidden="true">
    <div className="h-8 rounded bg-muted" />
    <div className="h-48 rounded bg-muted" />
  </div>
);