/**
 * Navigation bar component with Auth0 user menu.
 */
'use client';

import { useUser } from '@auth0/nextjs-auth0/client';
import Link from 'next/link';

export default function Navigation() {
  const { user, isLoading } = useUser();

  return (
    <nav className="bg-white shadow-md">
      <div className="container mx-auto px-4">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-8">
            <Link href="/" className="text-xl font-bold text-primary-600">
              ClearCare
            </Link>
            {user && (
              <>
                <Link
                  href="/upload"
                  className="text-gray-700 hover:text-primary-600 transition-colors"
                >
                  Upload
                </Link>
                <Link
                  href="/runs"
                  className="text-gray-700 hover:text-primary-600 transition-colors"
                >
                  Runs
                </Link>
              </>
            )}
          </div>

          <div className="flex items-center space-x-4">
            {isLoading ? (
              <div className="text-gray-500">Loading...</div>
            ) : user ? (
              <div className="flex items-center space-x-4">
                <span className="text-sm text-gray-700">
                  {user.name || user.email}
                </span>
                <a
                  href="/api/auth/logout"
                  className="text-sm text-gray-700 hover:text-primary-600"
                >
                  Sign Out
                </a>
              </div>
            ) : (
              <a href="/api/auth/login" className="btn-primary text-sm">
                Sign In
              </a>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}

