import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';

export type Route =
  | { name: 'home' }
  | { name: 'landing' }
  | { name: 'dashboard'; section: 'upload' | 'recruiter' | 'resumes' | 'profile' }
  | { name: 'results'; source: 'history' | 'upload' | 'guest' }
  | { name: 'guest' }
  | { name: 'setup' };

interface RouterState {
  route: Route;
  navigate: (route: Route) => void;
}

const RouterContext = createContext<RouterState | null>(null);

function parseHash(): Route {
  const hash = window.location.hash.replace(/^#/, '');
  if (hash === '/guest') return { name: 'guest' };
  if (hash === '/setup') return { name: 'setup' };
  if (hash === '/login') return { name: 'landing' };
  if (hash.startsWith('/dashboard')) {
    const section = (hash.split('/')[2] || 'upload') as 'upload' | 'recruiter' | 'resumes' | 'profile';
    return { name: 'dashboard', section: ['upload', 'recruiter', 'resumes', 'profile'].includes(section) ? section : 'upload' };
  }
  if (hash === '/results' || hash.startsWith('/results')) {
    const source = (hash.split('/')[2] || 'upload') as 'history' | 'upload' | 'guest';
    return { name: 'results', source: ['history', 'upload', 'guest'].includes(source) ? source : 'upload' };
  }
  return { name: 'home' };
}

function toHash(route: Route): string {
  switch (route.name) {
    case 'home': return '';
    case 'landing': return '/login';
    case 'guest': return '/guest';
    case 'setup': return '/setup';
    case 'dashboard': return `/dashboard/${route.section}`;
    case 'results': return `/results/${route.source}`;
  }
}

export function RouterProvider({ children }: { children: ReactNode }) {
  const [route, setRoute] = useState<Route>(() => parseHash());

  const navigate = useCallback((r: Route) => {
    const hash = toHash(r);
    if (hash) {
      window.location.hash = hash;
    } else {
      window.location.hash = '';
    }
    setRoute(r);
    window.scrollTo(0, 0);
  }, []);

  useEffect(() => {
    const onHash = () => setRoute(parseHash());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  return <RouterContext.Provider value={{ route, navigate }}>{children}</RouterContext.Provider>;
}

export function useRouter() {
  const ctx = useContext(RouterContext);
  if (!ctx) throw new Error('useRouter must be used within RouterProvider');
  return ctx;
}
