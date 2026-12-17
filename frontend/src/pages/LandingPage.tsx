import { useState, type FormEvent } from 'react';
import { Mail, Lock, User as UserIcon, ArrowRight, AlertCircle } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { useRouter } from '@/context/RouterContext';
import { useToast } from '@/context/ToastContext';
import { ApiError } from '@/lib/api';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Logo } from '@/components/ui/Logo';

type Tab = 'login' | 'register';

export function LandingPage() {
  const { login, register } = useAuth();
  const { navigate } = useRouter();
  const { toast } = useToast();
  const [tab, setTab] = useState<Tab>('login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // login fields
  const [loginEmail, setLoginEmail] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  // register fields
  const [fullName, setFullName] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regPassword, setRegPassword] = useState('');
  const emailValid = (e: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);
  const passwordValid = (p: string) => p.length >= 6;

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!emailValid(loginEmail)) {
      setError('Please enter a valid email address.');
      return;
    }
    if (!passwordValid(loginPassword)) {
      setError('Password must be at least 6 characters.');
      return;
    }
    setLoading(true);
    try {
      await login(loginEmail, loginPassword);
      toast('Welcome back!', 'success');
      navigate({ name: 'dashboard', section: 'upload' });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not connect to server. Make sure the backend is running.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (fullName.trim().length < 2) {
      setError('Please enter your full name.');
      return;
    }
    if (!emailValid(regEmail)) {
      setError('Please enter a valid email address.');
      return;
    }
    if (!passwordValid(regPassword)) {
      setError('Password must be at least 6 characters.');
      return;
    }
    setLoading(true);
    try {
      await register(fullName, regEmail, regPassword);
      toast('Account created. Welcome to ResumeAI!', 'success');
      navigate({ name: 'dashboard', section: 'upload' });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not connect to server. Make sure the backend is running.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const switchTab = (t: Tab) => {
    setTab(t);
    setError(null);
  };

  const goToGuest = () => {
    navigate({ name: 'guest' });
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-sky-50 to-white relative overflow-hidden flex items-center justify-center p-4">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 h-96 w-96 rounded-full bg-sky-300/25 blur-3xl" />
        <div className="absolute -bottom-40 -left-40 h-96 w-96 rounded-full bg-blue-200/30 blur-3xl" />
        <div
          className="absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage: 'radial-gradient(circle at 1px 1px, #0369a1 1px, transparent 0)',
            backgroundSize: '40px 40px',
          }}
        />
      </div>

      <div className="relative w-full max-w-md animate-slide-up">
        {/* Logo header */}
        <div className="text-center mb-7">
          <button
            onClick={() => navigate({ name: 'home' })}
            className="inline-flex items-center gap-2.5 mb-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 rounded-lg"
          >
            <Logo size="xl" />
            <span className="text-2xl font-bold text-slate-900 tracking-tight">ResumeAI</span>
          </button>
          <p className="text-slate-500 text-sm">AI-powered resume analysis, scoring and job matching</p>
        </div>

        {/* Auth card */}
        <div className="bg-white border border-slate-200 rounded-2xl shadow-xl overflow-hidden">
          {/* Tabs */}
          <div className="flex border-b border-slate-200">
            {(['login', 'register'] as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => switchTab(t)}
                className={`flex-1 py-3.5 text-sm font-semibold capitalize transition-all relative ${
                  tab === t ? 'text-sky-600' : 'text-slate-400 hover:text-slate-700'
                }`}
              >
                {t === 'login' ? 'Login' : 'Register'}
                {tab === t && <span className="absolute bottom-0 left-0 right-0 h-0.5 bg-sky-600 rounded-t" />}
              </button>
            ))}
          </div>

          <div className="p-6">
            {error && (
              <div className="mb-4 flex items-start gap-2.5 rounded-xl bg-red-50 border border-red-200 px-4 py-3 text-sm text-red-700 animate-fade-in">
                <AlertCircle size={17} className="mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {tab === 'login' ? (
              <form onSubmit={handleLogin} className="space-y-4">
                <Input
                  type="email"
                  name="loginEmail"
                  label="Email"
                  placeholder="you@example.com"
                  icon={<Mail size={16} />}
                  value={loginEmail}
                  onChange={(e) => setLoginEmail(e.target.value)}
                  autoComplete="email"
                  required
                />
                <Input
                  type="password"
                  name="loginPassword"
                  label="Password"
                  placeholder="Enter your password"
                  icon={<Lock size={16} />}
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                />
                <Button type="submit" loading={loading} fullWidth size="lg">
                  Sign In
                </Button>
              </form>
            ) : (
              <form onSubmit={handleRegister} className="space-y-4">
                <Input
                  type="text"
                  name="fullName"
                  label="Full Name"
                  placeholder="Harsh Chaudhary"
                  icon={<UserIcon size={16} />}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  autoComplete="name"
                  required
                />
                <Input
                  type="email"
                  name="regEmail"
                  label="Email"
                  placeholder="you@example.com"
                  icon={<Mail size={16} />}
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                  autoComplete="email"
                  required
                />
                <Input
                  type="password"
                  name="regPassword"
                  label="Password"
                  placeholder="At least 6 characters"
                  icon={<Lock size={16} />}
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                  autoComplete="new-password"
                  required
                />
                <Button type="submit" loading={loading} fullWidth size="lg">
                  Create Account
                </Button>
              </form>
            )}
          </div>
        </div>

        {/* Guest link */}
        <div className="mt-5 text-center">
          <button
            onClick={goToGuest}
            className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-sky-600 transition-colors group"
          >
            Try without account
            <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
