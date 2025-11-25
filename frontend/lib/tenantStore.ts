type TenantState = {
  id: string | null;
  slug: string | null;
  name: string | null;
};

type TenantListener = (tenant: TenantState) => void;

const STORAGE_KEY = 'clearcare_tenant';

const listeners = new Set<TenantListener>();

let tenantState: TenantState = {
  id: null,
  slug: null,
  name: null,
};

const readFromStorage = (): TenantState | null => {
  if (typeof window === 'undefined') {
    return null;
  }

  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return {
      id: parsed?.id ?? null,
      slug: parsed?.slug ?? null,
      name: parsed?.name ?? null,
    };
  } catch {
    return null;
  }
};

const writeToStorage = (state: TenantState) => {
  if (typeof window === 'undefined') {
    return;
  }

  try {
    window.localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ id: state.id, slug: state.slug, name: state.name }),
    );
  } catch (error) {
    console.warn('[tenantStore] Failed to persist tenant to storage', error);
  }
};

const notify = () => {
  const snapshot = { ...tenantState };
  listeners.forEach((listener) => listener(snapshot));
};

if (typeof window !== 'undefined') {
  const stored = readFromStorage();
  if (stored) {
    tenantState = stored;
  }

  window.addEventListener('storage', (event) => {
    if (event.key !== STORAGE_KEY) return;
    const updated = readFromStorage();
    if (!updated) return;
    tenantState = updated;
    notify();
  });
}

const tenantStore = {
  getActiveTenant(): TenantState {
    return { ...tenantState };
  },

  setActiveTenant(tenant: { id?: string | null; slug?: string | null; name?: string | null }) {
    tenantState = {
      id: tenant.id ?? null,
      slug: tenant.slug ?? null,
      name: tenant.name ?? null,
    };
    writeToStorage(tenantState);
    notify();
  },

  on(event: 'change', listener: TenantListener) {
    if (event !== 'change') return;
    listeners.add(listener);
    listener({ ...tenantState });
  },

  off(event: 'change', listener: TenantListener) {
    if (event !== 'change') return;
    listeners.delete(listener);
  },
};

export type ActiveTenant = TenantState;

export default tenantStore;


