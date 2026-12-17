import { Upload, FileSearch, Wand2, TrendingUp } from 'lucide-react';
import { useAutoCycle } from '@/lib/useAutoCycle';

const STEPS = [
  { icon: Upload, title: 'Upload your resume', desc: 'Drop in a PDF — no account required to try it.' },
  { icon: FileSearch, title: 'AI parses & scores it', desc: 'Structured extraction plus five behavioral trait scores.' },
  { icon: Wand2, title: 'Get critique & matches', desc: 'Gap analysis against any job description, plus ranked job recommendations.' },
  { icon: TrendingUp, title: 'Iterate and improve', desc: 'Compare versions over time and prep for interviews with AI-generated questions.' },
];

export function HowItWorksFlow() {
  const [active] = useAutoCycle(STEPS.length, 2500);
  const progressPercent = (active / (STEPS.length - 1)) * 100;

  return (
    <div className="relative">
      {/* Connecting track with an animated fill + traveling dot, roughly under the card centers */}
      <div className="hidden lg:block absolute top-5 left-[12.5%] right-[12.5%] h-0.5 bg-slate-200">
        <div
          className="h-full bg-sky-500 transition-all duration-700 ease-in-out"
          style={{ width: `${progressPercent}%` }}
        />
        <div
          className="absolute -top-[7px] h-4 w-4 rounded-full bg-sky-500 shadow-lg shadow-sky-500/50 transition-all duration-700 ease-in-out"
          style={{ left: `${progressPercent}%`, transform: 'translateX(-50%)' }}
        />
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {STEPS.map((s, i) => {
          const Icon = s.icon;
          const isActive = i === active;
          return (
            <div
              key={s.title}
              className={`rounded-2xl bg-white border p-6 h-full transition-all duration-500 ${
                isActive ? 'border-sky-300 shadow-lg -translate-y-1' : 'border-slate-200 shadow-sm'
              }`}
            >
              <div className="flex items-center gap-3 mb-3">
                <div
                  className={`h-10 w-10 rounded-xl flex items-center justify-center font-bold text-sm shrink-0 transition-all duration-500 ${
                    isActive ? 'bg-sky-600 text-white scale-110 shadow-md shadow-sky-600/30' : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  {i + 1}
                </div>
                <Icon size={20} className={isActive ? 'text-sky-600' : 'text-slate-400'} />
              </div>
              <h3 className="font-semibold text-slate-900">{s.title}</h3>
              <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{s.desc}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
