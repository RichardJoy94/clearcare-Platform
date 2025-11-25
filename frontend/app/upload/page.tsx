/**
 * File upload page with drag-and-drop functionality.
 */
'use client';

import { useState, useCallback, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { getUser, isAuthenticated } from '@/app/auth/client';
import { apiClient } from '@/lib/api';
import tenantStore, { type ActiveTenant } from '@/lib/tenantStore';
import { useToast } from '@/lib/use-toast';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Upload, FileText, AlertCircle, CheckCircle2 } from 'lucide-react';
// import { useDropzone } from 'react-dropzone';

export default function UploadPage() {
  const router = useRouter();
  const { toast } = useToast();
  const [user, setUser] = useState<any>(null);
  const [userLoading, setUserLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [activeTenant, setActiveTenant] = useState<ActiveTenant>(tenantStore.getActiveTenant());

  useEffect(() => {
    const listener = (tenant: ActiveTenant) => setActiveTenant(tenant);
    tenantStore.on('change', listener);
    return () => tenantStore.off('change', listener);
  }, []);

  // Load user on component mount
  useEffect(() => {
    const loadUser = async () => {
      try {
        const authenticated = await isAuthenticated();
        if (authenticated) {
          const userData = await getUser();
          setUser(userData);
        } else {
          // User not authenticated, redirect or show error
          router.push('/dashboard');
        }
        setUserLoading(false);
      } catch (error) {
        console.error('Failed to load user:', error);
        setUserLoading(false);
      }
    };
    
    loadUser();
  }, [router]);

  const handleUpload = async (file: File) => {
    if (!activeTenant?.id) {
      const message = 'Please select a tenant before uploading.';
      setError(message);
      toast({
        title: 'Select a tenant',
        description: message,
        variant: 'destructive',
      });
      return;
    }

    try {
      setUploading(true);
      setError(null);
      setUploadProgress(0);

      // Step 1: Get presigned upload URL
      setUploadProgress(10);
      const presignedResponse = await apiClient.getPresignedUploadUrl({
        filename: file.name,
        content_type: file.type,
        file_size: file.size
      });

      // Step 2: Upload file directly to S3
      setUploadProgress(20);
      const formData = new FormData();
      
      // Add all the fields from the presigned POST
      Object.entries(presignedResponse.fields).forEach(([key, value]) => {
        formData.append(key, value as string);
      });
      
      // Add the file last
      formData.append('file', file);

      // Upload to S3 with progress tracking
      const xhr = new XMLHttpRequest();
      
      // Track upload progress
      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable) {
          const percentComplete = (event.loaded / event.total) * 70; // 70% for upload
          setUploadProgress(20 + percentComplete);
        }
      });

      // Wait for upload to complete
      await new Promise<void>((resolve, reject) => {
        xhr.onload = () => {
          if (xhr.status === 204 || xhr.status === 200) {
            resolve();
          } else {
            reject(new Error(`Upload failed with status ${xhr.status}`));
          }
        };
        xhr.onerror = () => reject(new Error('Upload failed'));
        xhr.open('POST', presignedResponse.url);
        xhr.send(formData);
      });

      // Step 3: Notify API that upload is complete
      setUploadProgress(90);
      const completeResponse = await apiClient.completePresignedUpload({
        s3_key: presignedResponse.s3_key,
        checksum: await calculateFileChecksum(file)
      });

      setUploadProgress(100);

      // Show success toast
      toast({
        title: "Upload successful!",
        description: `File uploaded successfully to S3. Key: ${presignedResponse.s3_key}`,
        action: (
          <Button
            size="sm"
            onClick={() => {
              // TODO: Trigger validation if needed
              router.push('/dashboard');
            }}
          >
            View Dashboard
          </Button>
        ),
      });

      // Auto-redirect after a short delay
      setTimeout(() => {
        router.push('/dashboard');
      }, 2000);

    } catch (err: any) {
      console.error('Upload error:', err);
      const errorMessage = err.response?.data?.detail 
        ? (Array.isArray(err.response.data.detail) 
            ? err.response.data.detail.map((e: any) => e.msg || e.message || JSON.stringify(e)).join(', ')
            : err.response.data.detail)
        : 'Upload failed. Please try again.';
      setError(errorMessage);
      toast({
        title: "Upload failed",
        description: errorMessage,
        variant: "destructive",
      });
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  // Helper function to calculate file checksum
  const calculateFileChecksum = async (file: File): Promise<string> => {
    const buffer = await file.arrayBuffer();
    const hashBuffer = await crypto.subtle.digest('SHA-256', buffer);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
  };


  // Simple file input handler
  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      handleUpload(file);
    }
  };

  if (userLoading || !activeTenant?.id) {
    return (
      <div className="flex justify-center items-center min-h-[400px]">
        <div className="text-muted-foreground">
          {!activeTenant?.id ? 'Please select a tenant first' : 'Loading...'}
        </div>
      </div>
    );
  }


  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Upload File</h1>
        <p className="text-muted-foreground mt-2">
          Upload healthcare data files for compliance validation
        </p>
      </div>

      {error && (
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <div className="flex items-center space-x-2 text-destructive">
              <AlertCircle className="h-4 w-4" />
              <div>
                <p className="font-medium">Upload Error</p>
                <p className="text-sm">{error}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Select File</CardTitle>
          <CardDescription>
            Drag and drop your file here, or click to browse
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="border-2 border-dashed border-muted-foreground/25 rounded-lg p-8 text-center">
            {uploading ? (
              <div className="space-y-4">
                <div className="mx-auto w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
                  <Upload className="h-6 w-6 text-primary animate-pulse" />
                </div>
                <div className="space-y-2">
                  <p className="text-sm font-medium">Uploading...</p>
                  <Progress value={uploadProgress} className="w-full max-w-xs mx-auto" />
                  <p className="text-xs text-muted-foreground">{Math.round(uploadProgress)}%</p>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="mx-auto w-12 h-12 rounded-full bg-muted flex items-center justify-center">
                  <Upload className="h-6 w-6 text-muted-foreground" />
                </div>
                <div>
                  <p className="text-sm font-medium">
                    Click to select a file or drag and drop
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    CSV, JSON, XLSX, XLS files up to 50MB
                  </p>
                </div>
                <input
                  type="file"
                  onChange={handleFileSelect}
                  accept=".csv,.xls,.xlsx,.json,.txt"
                  disabled={uploading || !activeTenant?.id}
                  className="mt-4"
                />
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Supported File Types</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-center space-x-3">
            <FileText className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-sm font-medium">CSV Files</p>
              <p className="text-xs text-muted-foreground">Comma-separated values</p>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <FileText className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-sm font-medium">JSON Files</p>
              <p className="text-xs text-muted-foreground">JavaScript Object Notation</p>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <FileText className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="text-sm font-medium">Excel Files</p>
              <p className="text-xs text-muted-foreground">XLSX and XLS spreadsheets</p>
            </div>
          </div>
          <div className="pt-3 border-t">
            <p className="text-xs text-muted-foreground">
              Maximum file size: 50MB
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

