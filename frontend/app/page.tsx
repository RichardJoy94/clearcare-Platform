/**
 * Main landing page - handles Auth0 callback and redirects to dashboard.
 */
'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    // Check if we're returning from Auth0 callback
    // The Auth0 SPA SDK in client.ts will auto-handle the callback when initialized
    // Just redirect to dashboard after a brief delay to allow callback processing
    const timer = setTimeout(() => {
      router.push('/dashboard');
    }, 100);
    
    return () => clearTimeout(timer);
  }, [router]);

  return (
    <div className="flex justify-center items-center min-h-screen">
      <div className="text-center">
        <h1 className="text-2xl font-bold mb-4">ClearCare Platform</h1>
        <p className="text-muted-foreground">Redirecting to dashboard...</p>
      </div>
    </div>
  );
}

