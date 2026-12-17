import { useState, type ReactNode } from 'react';
import { FileText, Upload, Users, User as UserIcon, LogOut, Menu, X } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { useRouter, type Route } from '@/context/RouterContext';
import { useToast } from '@/context/ToastContext';
import { resolveAssetUrl } from '@/lib/api';
import { Logo } from '@/components/ui/Logo';

interface DashboardLayoutProps {
  section: 'upload' | 'recruiter' | 'resumes' | 'profile';
  children: ReactNode;
}

const NAV_ITEMS: { key: 'upload' | 'recruiter' | 'resumes' | 'profile'; label: string; icon: typeof Upload; route: Route }[] = [
  { key: 'upload', label: 'Upload New Resume', icon: Upload, route: { name: 'dashboard', section: 'upload' } },
  { key: 'recruiter', label: 'Rank CVs (Recruiter)', icon: Users, route: { name: 'dashboard', section: 'recruiter' } },
  { key: 'resumes', label: 'My Resumes', icon: FileText, route: { name: 'dashboard', section: 'resumes' } },
  { key: 'profile', label: 'Profile', icon: UserIcon, route: { name: 'dashboard', section: 'profile' } },
];

export function DashboardLayout({ section, children }: DashboardLayoutProps) {
  const { userName, profile, logout } = useAuth();
  const { navigate } = useRouter();
  const { toast } = useToast();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleLogout = () => {
    logout();
    toast('You have been logged out.', 'info');
    navigate({ name: 'landing' });
  };

  const handleNav = (route: Route) => {
    navigate(route);
    setSidebarOpen(false);
  };

  const goToProfile = () => handleNav({ name: 'dashboard', section: 'profile' });

  const initials = (userName || 'U').split(' ').map((s) => s[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="min-h-screen bg-sky-50/40 flex flex-col">
      {/* Top navbar */}
      <header className="sticky top-0 z-50 h-16 border-b border-slate-200 bg-white/90 backdrop-blur-md flex items-center px-4 md:px-6">
        <button
          onClick={() => setSidebarOpen((o) => !o)}
          className="md:hidden h-10 w-10 rounded-lg hover:bg-slate-100 text-slate-600 flex items-center justify-center transition-colors"
          aria-label="Toggle navigation"
        >
          {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
        </button>

        <button
          onClick={() => navigate({ name: 'dashboard', section: 'upload' })}
          className="flex items-center gap-2.5 md:gap-3 ml-1 md:ml-0 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 rounded-lg"
        >
          <Logo size="md" />
          <span className="text-lg font-bold text-slate-900 tracking-tight">ResumeAI</span>
        </button>

        <div className="ml-auto flex items-center gap-3">
          <button
            onClick={goToProfile}
            aria-current={section === 'profile' ? 'page' : undefined}
            className="flex items-center gap-2.5 rounded-lg px-1.5 py-1 -mx-1.5 hover:bg-slate-100 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50"
            aria-label="Go to your profile"
          >
            {profile?.profile_picture ? (
              <img src={resolveAssetUrl(profile.profile_picture)} alt={userName || 'User'} className="h-9 w-9 rounded-full object-cover border border-slate-200" />
            ) : (
              <div className="h-9 w-9 rounded-full bg-sky-100 border border-sky-200 flex items-center justify-center text-sm font-semibold text-sky-700">
                {initials}
              </div>
            )}
            <span className="hidden sm:block text-sm font-medium text-slate-700 max-w-[180px] truncate">{userName}</span>
          </button>
          <button
            onClick={handleLogout}
            className="h-9 px-3 rounded-lg bg-white hover:bg-slate-50 text-slate-600 hover:text-slate-900 text-sm flex items-center gap-1.5 transition-colors border border-slate-200"
          >
            <LogOut size={15} />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </header>

      <div className="flex flex-1 relative">
        {/* Sidebar */}
        <aside
          className={`fixed md:sticky top-16 left-0 z-40 h-[calc(100vh-4rem)] w-64 border-r border-slate-200 bg-white transition-transform duration-300 ${
            sidebarOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
          }`}
        >
          <nav aria-label="Dashboard navigation" className="p-4 space-y-1.5">
            <p className="px-3 py-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Menu</p>
            {NAV_ITEMS.map((item) => {
              const active = section === item.key;
              const Icon = item.icon;
              return (
                <button
                  key={item.key}
                  onClick={() => handleNav(item.route)}
                  aria-current={active ? 'page' : undefined}
                  className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 ${
                    active
                      ? 'bg-sky-50 text-sky-700 border border-sky-200'
                      : 'text-slate-500 hover:text-slate-800 hover:bg-slate-50 border border-transparent'
                  }`}
                >
                  <Icon size={18} className={active ? 'text-sky-600' : ''} aria-hidden="true" />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Mobile overlay */}
        {sidebarOpen && (
          <div
            onClick={() => setSidebarOpen(false)}
            className="md:hidden fixed inset-0 top-16 z-30 bg-slate-900/40 backdrop-blur-sm"
          />
        )}

        {/* Main content */}
        <main className="flex-1 min-w-0 p-4 md:p-8">
          <div className="max-w-6xl mx-auto animate-fade-in">{children}</div>
        </main>
      </div>
    </div>
  );
}
