"use client";

import { useUser } from '@auth0/nextjs-auth0/client';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { User, LogOut } from 'lucide-react';

export function Navbar() {
  const { user, isLoading } = useUser();
  const auth0Domain = process.env.NEXT_PUBLIC_AUTH0_DOMAIN;
  const auth0ClientId = process.env.NEXT_PUBLIC_AUTH0_CLIENT_ID;
  const isAuth0Configured = auth0Domain && auth0ClientId && 
    auth0Domain !== 'localhost' && 
    auth0ClientId !== 'dev-placeholder';

  return (
    <header className="flex h-16 items-center justify-between border-b bg-background px-6">
      <div className="flex items-center">
        <h1 className="text-xl font-semibold">
          {process.env.NEXT_PUBLIC_APP_NAME || 'ClearCare Platform'}
        </h1>
      </div>
      
      {isAuth0Configured && (
        <div className="flex items-center space-x-4">
          {isLoading ? (
            <div className="text-sm text-muted-foreground">Loading...</div>
          ) : user ? (
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="relative h-8 w-8 rounded-full">
                  <User className="h-4 w-4" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="w-56" align="end" forceMount>
                <div className="flex items-center justify-start gap-2 p-2">
                  <div className="flex flex-col space-y-1 leading-none">
                    {user.name && <p className="font-medium">{user.name}</p>}
                    {user.email && (
                      <p className="w-[200px] truncate text-sm text-muted-foreground">
                        {user.email}
                      </p>
                    )}
                  </div>
                </div>
                <DropdownMenuItem className="cursor-pointer" asChild>
                  <a href="/api/auth/logout">
                    <LogOut className="mr-2 h-4 w-4" />
                    <span>Sign out</span>
                  </a>
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : (
            <Button asChild>
              <a href="/api/auth/login">Sign In</a>
            </Button>
          )}
        </div>
      )}
    </header>
  );
}
