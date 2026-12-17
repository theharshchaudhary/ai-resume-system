import { useEffect, useRef, type ReactNode } from 'react';
import {
  Sparkles, ArrowRight, Bot, ShieldCheck, BarChart3, Briefcase, GraduationCap,
  GitCompare, CheckCircle2,
  Target, Wand2, Users,
} from 'lucide-react';
import { useRouter } from '@/context/RouterContext';
import { Logo } from '@/components/ui/Logo';
import { TeamRing } from '@/components/marketing/TeamRing';
import { HowItWorksFlow } from '@/components/marketing/HowItWorksFlow';
import { Footer } from '@/components/marketing/Footer';
import { useSiteSettings } from '@/data/team';

function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          el.classList.add('in-view');
          observer.disconnect();
        }
      },
      { threshold: 0.15 }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return ref;
}

function Reveal({ children, className = '', delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useReveal<HTMLDivElement>();
  return (
    <div ref={ref} className={`reveal ${className}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

/** Lightweight CSS-only "3D" tilt — follows the cursor, no WebGL/three.js needed. */
function TiltCard({ children, className = '', maxTilt = 8 }: { children: ReactNode; className?: string; maxTilt?: number }) {
  const ref = useRef<HTMLDivElement>(null);

  const handleMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const el = ref.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    el.style.transform = `rotateY(${x * maxTilt * 2}deg) rotateX(${-y * maxTilt * 2}deg)`;
  };
  const handleLeave = () => {
    if (ref.current) ref.current.style.transform = 'rotateY(0deg) rotateX(0deg)';
  };

  return (
    <div className="tilt-perspective h-full">
      <div ref={ref} onMouseMove={handleMove} onMouseLeave={handleLeave} className={`tilt-card ${className}`}>
        {children}
      </div>
    </div>
  );
}

const FEATURES = [
  { icon: Bot, title: 'Multi-Agent AI Pipeline', desc: 'Parser, Profiler, Critique, and Recommendation agents each do one job well — no black-box monolith.' },
  { icon: ShieldCheck, title: '100% Local & Private', desc: 'Powered by Ollama + LLaMA 3.2 on your own machine. Your resume never touches an external API.' },
  { icon: BarChart3, title: 'Deterministic Trait Scoring', desc: 'Leadership, Problem Solving, Communication, Adaptability, and Technical Depth — scored consistently, not guessed.' },
  { icon: Target, title: 'ATS Match Score', desc: 'Paste a job post and see your match % with a checklist of every requirement: found, partly there, or missing.' },
  { icon: Wand2, title: 'Fix My Resume + Cover Letter', desc: 'Stronger bullets, a summary and a cover letter built only from your real experience. Download both as Word files.' },
  { icon: Users, title: 'Recruiter Mode', desc: 'Drop up to 20 CVs against one job post and get them ranked, with a CSV export. Nothing is stored.' },
  { icon: Briefcase, title: 'Explainable Job Matching', desc: 'Recommendations that show which skills drove each match, with one-click searches on Merojob, JobsNepal, Kumarijob and LinkedIn.' },
  { icon: GraduationCap, title: 'AI Interview Prep', desc: 'Technical and behavioral questions generated from your actual skills and projects.' },
  { icon: GitCompare, title: 'Version Comparison', desc: 'Track how your score and skills evolve across every resume revision.' },
];

export function MarketingPage() {
  const { navigate } = useRouter();
  const site = useSiteSettings();

  return (
    <div className="min-h-screen bg-white overflow-x-hidden">
      {/* Nav */}
      <header className="sticky top-0 z-50 h-16 border-b border-slate-200 bg-white/80 backdrop-blur-md flex items-center px-4 md:px-8">
        <div className="flex items-center gap-2.5">
          <Logo size="md" />
          <span className="text-lg font-bold text-slate-900 tracking-tight">ResumeAI</span>
        </div>
        <nav className="ml-auto flex items-center gap-2 sm:gap-3">
          <button
            onClick={() => navigate({ name: 'guest' })}
            className="h-9 px-3 sm:px-4 rounded-lg text-sm font-medium text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition-colors"
          >
            Try as Guest
          </button>
          <button
            onClick={() => navigate({ name: 'landing' })}
            className="h-9 px-4 rounded-lg text-sm font-medium bg-sky-600 hover:bg-sky-500 text-white shadow-md shadow-sky-600/20 transition-colors"
          >
            Login / Sign Up
          </button>
        </nav>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-40 -right-20 h-[28rem] w-[28rem] rounded-full bg-sky-300/25 blur-3xl animate-float-slow" />
          <div className="absolute top-40 -left-32 h-96 w-96 rounded-full bg-blue-200/30 blur-3xl animate-float-slow" style={{ animationDelay: '2s' }} />
        </div>

        <div className="relative max-w-6xl mx-auto px-4 md:px-8 pt-14 pb-20 md:pt-20 md:pb-28 grid md:grid-cols-2 gap-12 items-center">
          <div className="animate-slide-up">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 border border-sky-200 text-sky-700 text-xs font-medium px-3 py-1 mb-5">
              <Sparkles size={12} /> Multi-Agent AI · Runs Fully Local
            </span>
            <h1 className="text-4xl md:text-5xl font-extrabold text-slate-900 tracking-tight leading-[1.1]">
              Understand your resume like an AI recruiter would.
            </h1>
            <p className="mt-5 text-slate-600 text-base md:text-lg leading-relaxed max-w-lg">
              ResumeAI parses, scores, critiques, and matches your resume to real jobs — using a local multi-agent
              pipeline built on Ollama + LLaMA 3.2. No cloud APIs, no data leaving your machine.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button
                onClick={() => navigate({ name: 'landing' })}
                className="inline-flex items-center gap-2 h-12 px-6 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-medium shadow-lg shadow-sky-600/25 transition-all hover:-translate-y-0.5"
              >
                Get Started Free <ArrowRight size={17} />
              </button>
              <button
                onClick={() => navigate({ name: 'guest' })}
                className="inline-flex items-center gap-2 h-12 px-6 rounded-xl border border-slate-300 hover:border-sky-400 bg-white text-slate-700 font-medium transition-all hover:-translate-y-0.5"
              >
                Try Without an Account
              </button>
            </div>
            <p className="mt-4 text-xs text-slate-400">No credit card. No signup required for the guest demo.</p>
          </div>

          {/* 3D-ish hero mockup */}
          <div className="relative hidden md:block h-[300px] mt-6">
            <TiltCard className="h-full rounded-3xl bg-white border border-slate-200 shadow-2xl p-6">
              <div className="flex items-center justify-between mb-5">
                <div>
                  <p className="text-xs text-slate-400 uppercase tracking-wider">Composite Score</p>
                  <p className="text-4xl font-bold text-sky-600 mt-1">86</p>
                </div>
                <div className="h-11 w-11 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center">
                  <CheckCircle2 size={20} className="text-emerald-600" />
                </div>
              </div>
              {[
                { label: 'Technical Depth', v: 92 },
                { label: 'Problem Solving', v: 88 },
                { label: 'Communication', v: 74 },
                { label: 'Leadership', v: 65 },
              ].map((t) => (
                <div key={t.label} className="mb-3">
                  <div className="flex justify-between text-xs text-slate-500 mb-1">
                    <span>{t.label}</span><span className="font-semibold text-slate-700">{t.v}</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                    <div className="h-full rounded-full bg-sky-500" style={{ width: `${t.v}%` }} />
                  </div>
                </div>
              ))}
            </TiltCard>

            <div className="absolute -top-6 -right-4 bg-white rounded-2xl border border-slate-200 shadow-xl px-4 py-3 animate-float" style={{ ['--float-rot' as string]: '-3deg' }}>
              <div className="flex items-center gap-2">
                <Briefcase size={16} className="text-sky-600" />
                <span className="text-xs font-semibold text-slate-800">94% Job Match</span>
              </div>
            </div>

            <div className="absolute -bottom-6 -left-6 bg-white rounded-2xl border border-slate-200 shadow-xl px-4 py-3 animate-float" style={{ animationDelay: '1.2s', ['--float-rot' as string]: '2deg' }}>
              <div className="flex items-center gap-2">
                <ShieldCheck size={16} className="text-emerald-600" />
                <span className="text-xs font-semibold text-slate-800">Runs 100% Local</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="max-w-6xl mx-auto px-4 md:px-8 py-16 md:py-24 scroll-mt-20">
        <Reveal className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-bold text-slate-900">Everything a resume review should be</h2>
          <p className="mt-3 text-slate-500">One pipeline, on your own computer. Your resume stays with you.</p>
        </Reveal>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map((f, i) => {
            const Icon = f.icon;
            return (
              <Reveal key={f.title} delay={i * 60}>
                <TiltCard maxTilt={4} className="h-full rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-lg p-6 transition-shadow">
                  <div className="h-11 w-11 rounded-xl bg-sky-50 border border-sky-200 flex items-center justify-center mb-4">
                    <Icon size={20} className="text-sky-600" />
                  </div>
                  <h3 className="font-semibold text-slate-900">{f.title}</h3>
                  <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{f.desc}</p>
                </TiltCard>
              </Reveal>
            );
          })}
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="bg-sky-50/60 border-y border-sky-100 scroll-mt-20">
        <div className="max-w-6xl mx-auto px-4 md:px-8 py-16 md:py-24">
          <Reveal className="text-center max-w-2xl mx-auto mb-14">
            <h2 className="text-3xl font-bold text-slate-900">How it works</h2>
            <p className="mt-3 text-slate-500">From PDF or Word file to interview-ready in four steps.</p>
          </Reveal>
          <Reveal>
            <HowItWorksFlow />
          </Reveal>
        </div>
      </section>

      {/* Team (edited on the /setup page) */}
      {site.show_team && site.team.length > 0 && (
        <section id="team" className="max-w-6xl mx-auto px-4 md:px-8 py-16 md:py-24 scroll-mt-20">
          <Reveal className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl font-bold text-slate-900">{site.team_title || 'Built by'}</h2>
            {site.team_subtitle && <p className="mt-3 text-slate-500">{site.team_subtitle}</p>}
          </Reveal>
          <Reveal delay={100}>
            <TeamRing members={site.team} />
          </Reveal>
        </section>
      )}

      {/* Final CTA */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-0 left-1/2 -translate-x-1/2 h-72 w-[36rem] rounded-full bg-sky-300/20 blur-3xl" />
        </div>
        <div className="relative max-w-3xl mx-auto px-4 md:px-8 py-16 md:py-20 text-center">
          <Reveal>
            <h2 className="text-3xl font-bold text-slate-900">Ready to see how your resume scores?</h2>
            <p className="mt-3 text-slate-500">Try it instantly with no account, or sign up to save your history and unlock every feature.</p>
            <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
              <button
                onClick={() => navigate({ name: 'guest' })}
                className="inline-flex items-center gap-2 h-12 px-6 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-medium shadow-lg shadow-sky-600/25 transition-all hover:-translate-y-0.5"
              >
                Try Without an Account <ArrowRight size={17} />
              </button>
              <button
                onClick={() => navigate({ name: 'landing' })}
                className="inline-flex items-center gap-2 h-12 px-6 rounded-xl border border-slate-300 hover:border-sky-400 bg-white text-slate-700 font-medium transition-all hover:-translate-y-0.5"
              >
                Create Free Account
              </button>
            </div>
          </Reveal>
        </div>
      </section>

      <Footer />
    </div>
  );
}
