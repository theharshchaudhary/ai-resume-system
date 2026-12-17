import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { AUTH_KEYS } from '@/lib/storage';
import { api, setOnAuthFailure } from '@/lib/api';
import type { UserProfile } from '@/types';

interface AuthState {
  isAuthenticated: boolean;
  userName: string | null;
  userId: number | null;
  profile: UserProfile | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (full_name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
  updateProfileName: (name: string) => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => !!localStorage.getItem(AUTH_KEYS.authToken));
  const [userName, setUserName] = useState<string | null>(() => localStorage.getItem(AUTH_KEYS.userName));
  const [userId, setUserId] = useState<number | null>(() => {
    const v = localStorage.getItem(AUTH_KEYS.userId);
    return v ? Number(v) : null;
  });
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(false);
  const initialized = useRef(false);

  const logout = useCallback(() => {
    const refreshToken = localStorage.getItem(AUTH_KEYS.refreshToken);
    if (refreshToken) {
      api.logout(refreshToken).catch(() => {
        // best-effort — local session is cleared regardless of network state
      });
    }
    localStorage.removeItem(AUTH_KEYS.authToken);
    localStorage.removeItem(AUTH_KEYS.refreshToken);
    localStorage.removeItem(AUTH_KEYS.userId);
    localStorage.removeItem(AUTH_KEYS.userName);
    setIsAuthenticated(false);
    setUserName(null);
    setUserId(null);
    setProfile(null);
    // ResultContext/ChatWidget sit outside AuthProvider's subtree, so they
    // can't be reached directly — broadcast instead. Without this, the
    // previous user's resume analysis and chat transcript stay visible to
    // whoever uses the app next on the same machine.
    window.dispatchEvent(new Event('resumeai:logout'));
  }, []);

  useEffect(() => {
    setOnAuthFailure(() => {
      logout();
    });
  }, [logout]);

  const refreshProfile = useCallback(async () => {
    if (!localStorage.getItem(AUTH_KEYS.authToken)) return;
    setLoading(true);
    try {
      const p = await api.getProfile();
      setProfile(p);
      if (p.full_name) {
        setUserName(p.full_name);
        localStorage.setItem(AUTH_KEYS.userName, p.full_name);
      }
    } catch {
      // ignore profile load errors
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;
    if (isAuthenticated) {
      refreshProfile();
    }
  }, [isAuthenticated, refreshProfile]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await api.login(email, password);
    localStorage.setItem(AUTH_KEYS.authToken, data.access_token);
    localStorage.setItem(AUTH_KEYS.refreshToken, data.refresh_token);
    localStorage.setItem(AUTH_KEYS.userId, String(data.user_id));
    localStorage.setItem(AUTH_KEYS.userName, data.full_name);
    setUserId(data.user_id);
    setUserName(data.full_name);
    setIsAuthenticated(true);
    setProfile({ full_name: data.full_name, user_id: data.user_id });
    refreshProfile();
  }, [refreshProfile]);

  const register = useCallback(async (full_name: string, email: string, password: string) => {
    await api.register(full_name, email, password);
    await login(email, password);
  }, [login]);

  const updateProfileName = useCallback((name: string) => {
    setUserName(name);
    localStorage.setItem(AUTH_KEYS.userName, name);
  }, []);

  return (
    <AuthContext.Provider value={{ isAuthenticated, userName, userId, profile, loading, login, register, logout, refreshProfile, updateProfileName }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
