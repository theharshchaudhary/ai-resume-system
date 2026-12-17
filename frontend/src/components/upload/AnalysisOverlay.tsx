interface AnalysisOverlayProps {
  show: boolean;
}

export function AnalysisOverlay({ show }: AnalysisOverlayProps) {
  if (!show) return null;
  return (
    <div className="fixed inset-0 z-[180] bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-6 animate-fade-in">
      <div className="flex flex-col items-center text-center max-w-md animate-slide-up bg-white rounded-2xl shadow-2xl px-8 py-10">
        <div className="relative mb-8">
          <div className="h-24 w-24 rounded-full border-4 border-slate-200 border-t-sky-500 animate-spin-slow" />
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="h-12 w-12 rounded-full bg-sky-100 animate-pulse-soft" />
          </div>
        </div>
        <h2 className="text-xl font-semibold text-slate-900 mb-2">Analysing your resume with AI...</h2>
        <p className="text-slate-500 text-sm leading-relaxed">
          This usually takes 5-10 seconds. Please don't close this page.
        </p>
        <div className="mt-6 flex gap-1.5">
          <span className="h-2 w-2 rounded-full bg-sky-500 typing-dot" style={{ animationDelay: '0ms' }} />
          <span className="h-2 w-2 rounded-full bg-sky-500 typing-dot" style={{ animationDelay: '200ms' }} />
          <span className="h-2 w-2 rounded-full bg-sky-500 typing-dot" style={{ animationDelay: '400ms' }} />
        </div>
      </div>
    </div>
  );
}
