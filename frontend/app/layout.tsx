'use client';

import { Inter } from 'next/font/google';
import './globals.css';
import { Sidebar } from '@/components/layout/sidebar';
import Navbar from '@/app/(components)/Navbar';
import { TenantProvider } from '@/lib/tenant-context';
import { Toaster } from '@/components/ui/toaster';
import '@/app/auth/client';

const inter = Inter({ subsets: ['latin'] });

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <TenantProvider>
          <div className="min-h-screen bg-background">
            <div className="flex h-screen">
              <Sidebar />
              <div className="flex flex-1 flex-col overflow-hidden">
                <Navbar />
                <main className="flex-1 overflow-y-auto p-6">
                  {children}
                </main>
              </div>
            </div>
            <Toaster />
          </div>
        </TenantProvider>
      </body>
    </html>
  );
}

