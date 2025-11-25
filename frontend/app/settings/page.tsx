/**
 * Settings page for tenant configuration and API information.
 */
'use client';

import { useState, useEffect } from 'react';
import { getUser, isAuthenticated } from '@/app/auth/client';
import { useTenant } from '@/lib/tenant-context';
import { apiClient } from '@/lib/api';
import { useToast } from '@/lib/use-toast';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { 
  Copy, 
  CheckCircle2, 
  Settings as SettingsIcon,
  Server,
  Building2 
} from 'lucide-react';

interface TenantInfo {
  id: string;
  name?: string;
  slug?: string;
  s3_bucket?: string;
  plan_tier?: string;
}

export default function SettingsPage() {
  const [user, setUser] = useState<any>(null);
  const [userLoading, setUserLoading] = useState(true);
  const { tenantId, setTenantId } = useTenant();
  const { toast } = useToast();
  const [tenantInfo, setTenantInfo] = useState<TenantInfo | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);

  const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

  // Load user on component mount
  useEffect(() => {
    const loadUser = async () => {
      try {
        const isAuth = await isAuthenticated();
        if (isAuth) {
          const userData = await getUser();
          setUser(userData);
        }
      } catch (error) {
        console.error('Failed to load user:', error);
      } finally {
        setUserLoading(false);
      }
    };
    
    loadUser();
  }, []);

  useEffect(() => {
    if (tenantId && !userLoading) {
      loadTenantInfo();
    }
  }, [tenantId, userLoading]);

  const loadTenantInfo = async () => {
    try {
      setLoading(true);
      setError(null);
      // Note: This would need a proper tenant info endpoint
      // For now, we'll use placeholder data
      setTenantInfo({
        id: tenantId || '',
        s3_bucket: 'clearcare-dev-bucket',
        plan_tier: 'basic'
      });
    } catch (err: any) {
      console.error('Failed to load tenant info:', err);
      setError('Failed to load tenant information');
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(label);
      toast({
        title: "Copied!",
        description: `${label} copied to clipboard`,
      });
      setTimeout(() => setCopied(null), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
      toast({
        title: "Copy failed",
        description: "Failed to copy to clipboard",
        variant: "destructive",
      });
    }
  };

  const handleTenantIdChange = (newTenantId: string) => {
    setTenantId(newTenantId.trim() || null);
    toast({
      title: "Tenant ID updated",
      description: "Tenant ID has been updated",
    });
  };

  if (userLoading) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <div className="text-muted-foreground">Loading...</div>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-2">Manage your tenant configuration and API settings</p>
      </div>

      {/* Tenant Configuration */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2">
            <Building2 className="h-5 w-5" />
            <CardTitle>Tenant Configuration</CardTitle>
          </div>
          <CardDescription>
            Configure your tenant ID and view tenant information
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-2">
            <Label htmlFor="tenant-id">Tenant UUID</Label>
            <div className="flex space-x-2">
              <Input
                id="tenant-id"
                value={tenantId || ''}
                onChange={(e) => handleTenantIdChange(e.target.value)}
                placeholder="Enter your tenant UUID..."
                className="flex-1"
              />
            </div>
            <p className="text-xs text-muted-foreground">
              This UUID identifies your organization in the ClearCare Platform
            </p>
          </div>

          {tenantInfo && (
            <div className="space-y-4 pt-4 border-t">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tenant ID</Label>
                  <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                    <code className="text-sm">{tenantInfo.id}</code>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => copyToClipboard(tenantInfo.id, 'Tenant ID')}
                    >
                      {copied === 'Tenant ID' ? (
                        <CheckCircle2 className="h-4 w-4" />
                      ) : (
                        <Copy className="h-4 w-4" />
                      )}
                    </Button>
                  </div>
                </div>

                {tenantInfo.s3_bucket && (
                  <div className="space-y-2">
                    <Label>S3 Bucket Name</Label>
                    <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                      <code className="text-sm">{tenantInfo.s3_bucket}</code>
                      <Badge variant="secondary">Read Only</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Your dedicated S3 bucket for file storage
                    </p>
                  </div>
                )}

                {tenantInfo.plan_tier && (
                  <div className="space-y-2">
                    <Label>Plan Tier</Label>
                    <div className="p-3 border rounded-lg bg-muted/50">
                      <Badge variant="outline" className="capitalize">
                        {tenantInfo.plan_tier}
                      </Badge>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* API Configuration */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2">
            <Server className="h-5 w-5" />
            <CardTitle>API Configuration</CardTitle>
          </div>
          <CardDescription>
            API base URL for integration and development
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>API Base URL</Label>
            <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
              <code className="text-sm">{API_BASE_URL}</code>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => copyToClipboard(API_BASE_URL, 'API Base URL')}
              >
                {copied === 'API Base URL' ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : (
                  <Copy className="h-4 w-4" />
                )}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              Use this URL for API integrations and development
            </p>
          </div>

          <div className="pt-4 border-t">
            <h4 className="font-medium mb-2">Authentication</h4>
            <div className="space-y-2 text-sm text-muted-foreground">
              <p>• Include your tenant ID in the <code>X-Tenant-Id</code> header</p>
              <p>• Use Bearer token authentication when Auth0 is configured</p>
              <p>• API documentation available at <code>{API_BASE_URL}/docs</code></p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* App Information */}
      <Card>
        <CardHeader>
          <div className="flex items-center space-x-2">
            <SettingsIcon className="h-5 w-5" />
            <CardTitle>Application Information</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div>
              <Label className="text-xs text-muted-foreground">App Name</Label>
              <p className="font-medium">{process.env.NEXT_PUBLIC_APP_NAME || 'ClearCare Platform'}</p>
            </div>
            <div>
              <Label className="text-xs text-muted-foreground">Version</Label>
              <p className="font-medium">1.0.0</p>
            </div>
          </div>

          {error && (
            <div className="p-3 border border-destructive rounded-lg bg-destructive/10">
              <p className="text-sm text-destructive">{error}</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
