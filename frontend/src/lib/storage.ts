const PREFIX = 'resumeai_';

export const storage = {
  get(key: string): string | null {
    try {
      return localStorage.getItem(PREFIX + key);
    } catch {
      return null;
    }
  },
  set(key: string, value: string): void {
    try {
      localStorage.setItem(PREFIX + key, value);
    } catch {
      // ignore
    }
  },
  remove(key: string): void {
    try {
      localStorage.removeItem(PREFIX + key);
    } catch {
      // ignore
    }
  },
  getJSON<T>(key: string): T | null {
    const raw = storage.get(key);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return null;
    }
  },
  setJSON(key: string, value: unknown): void {
    storage.set(key, JSON.stringify(value));
  },
};

// Auth keys (stored without prefix per spec)
export const AUTH_KEYS = {
  authToken: 'auth_token',
  refreshToken: 'refresh_token',
  userId: 'user_id',
  userName: 'user_name',
};

// App keys (prefixed)
export const APP_KEYS = {
  lastResult: 'last_result',
  guestResult: 'guest_result',
  chatHistory: 'chat_history',  // ← add
};