"use client";

import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

interface TenantContextType {
  tenantId: string | null;
  setTenantId: (id: string | null) => void;
}

const TenantContext = createContext<TenantContextType>({
  tenantId: null,
  setTenantId: () => {},
});

export function useTenant() {
  return useContext(TenantContext);
}

export function TenantProvider({ children }: { children: React.ReactNode }) {
  const [tenantId, setTenantIdState] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [tempTenantId, setTempTenantId] = useState('');

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const stored = localStorage.getItem('tenant_id');
      if (stored) {
        setTenantIdState(stored);
      } else {
        // Set a default tenant ID for testing
        setTenantIdState('f8bdeae0-e18f-4d6e-ab18-b18159401fbe');
        localStorage.setItem('tenant_id', 'f8bdeae0-e18f-4d6e-ab18-b18159401fbe');
      }
    }
  }, []);

  const setTenantId = (id: string | null) => {
    setTenantIdState(id);
    if (typeof window !== 'undefined') {
      if (id) {
        localStorage.setItem('tenant_id', id);
        localStorage.removeItem('tenant_slug');
      } else {
        localStorage.removeItem('tenant_id');
        localStorage.removeItem('tenant_slug');
      }
    }
  };

  const handleSetTenantId = () => {
    if (tempTenantId.trim()) {
      setTenantId(tempTenantId.trim());
      setShowModal(false);
    }
  };

  return (
    <TenantContext.Provider value={{ tenantId, setTenantId }}>
      {children}
      <Dialog open={showModal} onOpenChange={setShowModal}>
        <DialogContent className="sm:max-w-[425px]">
          <DialogHeader>
            <DialogTitle>Tenant Configuration</DialogTitle>
            <DialogDescription>
              Please enter your Tenant UUID to continue. This is required for accessing the ClearCare Platform.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="tenant-id" className="text-right">
                Tenant UUID
              </Label>
              <Input
                id="tenant-id"
                value={tempTenantId}
                onChange={(e) => setTempTenantId(e.target.value)}
                className="col-span-3"
                placeholder="Enter tenant UUID..."
              />
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleSetTenantId} disabled={!tempTenantId.trim()}>
              Continue
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </TenantContext.Provider>
  );
}
