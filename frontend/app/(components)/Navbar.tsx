/**
 * Navigation bar with authentication controls.
 */
'use client';

import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { User, LogIn, LogOut } from 'lucide-react';
import { login, logout, getUser, isAuthenticated } from '@/app/auth/client';

export default function Navbar() {
  const [user, setUser] = useState<any>(null);
  const [isAuth, setIsAuth] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        // Force clear any stale state first
        console.log('[Navbar] Checking auth state on mount...');
        const ok = await isAuthenticated();
        console.log('[Navbar] isAuthenticated() returned:', ok);
        setIsAuth(ok);
        if (ok) {
          const u = await getUser();
          console.log('[Navbar] getUser() returned:', u ? u.email : 'null');
          setUser(u);
        } else {
          setUser(null);
        }
      } catch (e) {
        console.error('[Navbar] Error checking auth:', e);
        setIsAuth(false);
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleLogin = async () => {
    try {
      setLoading(true);
      console.log('[Navbar] Starting login...');
      
      // Clear any stale auth state before attempting login
      setIsAuth(false);
      setUser(null);
      
      // Call login - this will redirect to Auth0 if configured correctly
      await login();
      
      // Note: For Auth0, login() will redirect immediately, so code below won't execute
      // For mock mode, we check auth state after a brief delay
      await new Promise(resolve => setTimeout(resolve, 100));
      const ok = await isAuthenticated();
      setIsAuth(ok);
      if (ok) {
        const u = await getUser();
        setUser(u);
      }
    } catch (error: any) {
      console.error('[Navbar] Login failed:', error);
      // If login failed (e.g., Auth0 config error), show error and stay on page
      alert(`Login error: ${error.message || 'Please check console for details'}`);
      setIsAuth(false);
      setUser(null);
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try {
      setLoading(true);
      await logout();
      // Reflect logout immediately in UI
      setUser(null);
      setIsAuth(false);
    } catch (error) {
      console.error('Logout failed:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <nav className="bg-white shadow-sm border-b">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <h1 className="text-xl font-bold text-gray-900">
                ClearCare Platform
              </h1>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            {loading ? (
              <div className="text-sm text-gray-500">Loading...</div>
            ) : isAuth && user ? (
              <div className="flex items-center space-x-3">
                <Badge variant="secondary" className="flex items-center space-x-1">
                  <User className="h-3 w-3" />
                  <span>{user.email}</span>
                </Badge>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleLogout}
                  className="flex items-center space-x-1"
                >
                  <LogOut className="h-3 w-3" />
                  <span>Sign Out</span>
                </Button>
              </div>
            ) : (
              <Button
                variant="default"
                size="sm"
                onClick={handleLogin}
                className="flex items-center space-x-1"
              >
                <LogIn className="h-3 w-3" />
                <span>Sign In</span>
              </Button>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}