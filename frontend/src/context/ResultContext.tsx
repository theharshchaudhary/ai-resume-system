import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { APP_KEYS, storage } from '@/lib/storage';
import type { StoredResult } from '@/types';

interface ResultState {
  result: StoredResult | null;
  isGuest: boolean;
  setResult: (r: StoredResult, guest?: boolean) => void;
  clear: () => void;
}

const ResultContext = createContext<ResultState | null>(null);

export function ResultProvider({ children }: { children: ReactNode }) {
  const [result, setResultState] = useState<StoredResult | null>(() => storage.getJSON<StoredResult>(APP_KEYS.lastResult));
  const [isGuest, setIsGuest] = useState<boolean>(() => storage.getJSON<StoredResult>(APP_KEYS.guestResult) !== null && !storage.getJSON<StoredResult>(APP_KEYS.lastResult));

  const setResult = useCallback((r: StoredResult, guest = false) => {
    setResultState(r);
    setIsGuest(guest);
    if (guest) {
      storage.setJSON(APP_KEYS.guestResult, r);
    } else {
      storage.setJSON(APP_KEYS.lastResult, r);
      storage.remove(APP_KEYS.guestResult);
    }
  }, []);

  const clear = useCallback(() => {
    setResultState(null);
    setIsGuest(false);
    storage.remove(APP_KEYS.lastResult);
    storage.remove(APP_KEYS.guestResult);
  }, []);

  // AuthContext sits outside this provider and can't call `clear()`
  // directly, so it broadcasts on logout instead — otherwise the previous
  // user's analysis stays visible to whoever uses the app next.
  useEffect(() => {
    window.addEventListener('resumeai:logout', clear);
    return () => window.removeEventListener('resumeai:logout', clear);
  }, [clear]);

  return <ResultContext.Provider value={{ result, isGuest, setResult, clear }}>{children}</ResultContext.Provider>;
}

export function useResult() {
  const ctx = useContext(ResultContext);
  if (!ctx) throw new Error('useResult must be used within ResultProvider');
  return ctx;
}
