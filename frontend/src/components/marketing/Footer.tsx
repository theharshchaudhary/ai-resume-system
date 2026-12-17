import { Github, Sparkles } from 'lucide-react';
import { Logo } from '@/components/ui/Logo';
import { useRouter } from '@/context/RouterContext';
import { useSiteSettings } from '@/data/team';

// Repo link is real (confirmed via git remote). The team comes from the /setup
// page ("Your team"); a member with a link shows as a link, otherwise plain text.
const REPO_URL = 'https://github.com/theharshchaudhary/ai-resume-system';

const PRODUCT_LINKS = [
  { label: 'Features', href: '#features' },
  { label: 'How It Works', href: '#how-it-works' },
  { label: 'Meet the Team', href: '#team' },
];

export function Footer() {
  const { navigate } = useRouter();
  const year = new Date().getFullYear();
  const site = useSiteSettings();
  const showTeam = site.show_team && site.team.length > 0;
  const productLinks = showTeam ? PRODUCT_LINKS : PRODUCT_LINKS.filter((l) => l.href !== '#team');

  return (
    <footer className="border-t border-slate-200 bg-slate-50/60">
      <div className="max-w-6xl mx-auto px-4 md:px-8 py-12 grid sm:grid-cols-2 lg:grid-cols-4 gap-10">
        <div>
          <div className="flex items-center gap-2.5 mb-3">
            <Logo size="sm" />
            <span className="text-base font-bold text-slate-900 tracking-tight">ResumeAI</span>
          </div>
          <p className="text-sm text-slate-500 leading-relaxed max-w-xs">
            A privacy-first, multi-agent resume analysis platform — parses, scores, critiques, and
            matches your resume to jobs, entirely on local infrastructure.
          </p>
          <a
            href={REPO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 mt-4 text-sm text-slate-500 hover:text-sky-600 transition-colors"
          >
            <Github size={16} /> View source on GitHub
          </a>
        </div>

        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">Product</p>
          <ul className="space-y-2.5">
            {productLinks.map((l) => (
              <li key={l.href}>
                <a href={l.href} className="text-sm text-slate-600 hover:text-sky-600 transition-colors">{l.label}</a>
              </li>
            ))}
            <li>
              <button onClick={() => navigate({ name: 'guest' })} className="text-sm text-slate-600 hover:text-sky-600 transition-colors">
                Try as Guest
              </button>
            </li>
            <li>
              <button onClick={() => navigate({ name: 'landing' })} className="text-sm text-slate-600 hover:text-sky-600 transition-colors">
                Login / Sign Up
              </button>
            </li>
          </ul>
        </div>

        {showTeam && (
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">Team</p>
          <ul className="space-y-2.5">
            {site.team.map((m, i) => (
              <li key={`${i}-${m.name}`}>
                {m.url ? (
                  <a href={m.url} target="_blank" rel="noopener noreferrer" className="text-sm text-slate-600 hover:text-sky-600 transition-colors">
                    {m.name}
                  </a>
                ) : (
                  <span className="text-sm text-slate-600">{m.name}</span>
                )}
              </li>
            ))}
          </ul>
        </div>
        )}

        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">Academic Project</p>
          <p className="text-sm text-slate-600 leading-relaxed">
            Final-year capstone at Nepal College of Information Technology (NCIT), affiliated with Pokhara University.
          </p>
        </div>
      </div>

      <div className="border-t border-slate-200">
        <div className="max-w-6xl mx-auto px-4 md:px-8 py-5 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-xs text-slate-400">&copy; {year} ResumeAI. All rights reserved.</p>
          <p className="text-xs text-slate-400 flex items-center gap-1.5">
            <Sparkles size={12} className="text-sky-500" /> Built with React, FastAPI &amp; Ollama
          </p>
        </div>
      </div>
    </footer>
  );
}
