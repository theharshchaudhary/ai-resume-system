import { useEffect, useState } from 'react';
import { ArrowLeft, UserPlus, FileText, BarChart3, MessageSquare, Briefcase, ListChecks, Lock, PlayCircle, GraduationCap, Download, Wand2, Mail } from 'lucide-react';
import { useResult } from '@/context/ResultContext';
import { useAuth } from '@/context/AuthContext';
import { useRouter, type Route } from '@/context/RouterContext';
import { useToast } from '@/context/ToastContext';
import { api, ApiError } from '@/lib/api';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Logo } from '@/components/ui/Logo';
import { SummaryTab } from './results/SummaryTab';
import { TraitsTab } from './results/TraitsTab';
import { CritiqueTab } from './results/CritiqueTab';
import { JobsTab } from './results/JobsTab';
import { ChatbotTab } from './results/ChatbotTab';
import { InterviewPrepTab } from './results/InterviewPrepTab';
import { ImproveTab } from './results/ImproveTab';
import { CoverLetterTab } from './results/CoverLetterTab';
import { PrintReport } from './results/PrintReport';
import type { Critique, JobRecommendation, InterviewPrep } from '@/types';

function LockedFeatureCard({ label, onSignUp }: { label: string; onSignUp: () => void }) {
  return (
    <Card className="p-12 text-center">
      <div className="flex flex-col items-center">
        <div className="h-14 w-14 rounded-2xl bg-sky-50 border border-sky-200 flex items-center justify-center mb-4">
          <Lock size={24} className="text-sky-600" />
        </div>
        <p className="text-slate-800 font-medium">{label} is a signed-in feature</p>
        <p className="text-slate-500 text-sm mt-1 max-w-sm">Create a free account to unlock this on your resume, plus save your history for later.</p>
        <Button className="mt-5" onClick={onSignUp} icon={<UserPlus size={16} />}>
          Sign Up Free
        </Button>
      </div>
    </Card>
  );
}

type TabKey = 'summary' | 'traits' | 'critique' | 'improve' | 'letter' | 'jobs' | 'interview' | 'chatbot';

const TABS: { key: TabKey; label: string; icon: typeof FileText }[] = [
  { key: 'summary', label: 'Summary', icon: FileText },
  { key: 'traits', label: 'Trait Scores', icon: BarChart3 },
  { key: 'critique', label: 'Critique', icon: ListChecks },
  { key: 'improve', label: 'Fix My Resume', icon: Wand2 },
  { key: 'letter', label: 'Cover Letter', icon: Mail },
  { key: 'jobs', label: 'Job Matches', icon: Briefcase },
  { key: 'interview', label: 'Interview Prep', icon: GraduationCap },
  { key: 'chatbot', label: 'Chatbot', icon: MessageSquare },
];

interface ResultsPageProps {
  source: 'history' | 'upload' | 'guest';
}

export function ResultsPage({ source }: ResultsPageProps) {
  const { result, isGuest } = useResult();
  const { isAuthenticated } = useAuth();
  const { navigate } = useRouter();
  const { toast } = useToast();
  const [tab, setTab] = useState<TabKey>('summary');
  const [preparingReport, setPreparingReport] = useState(false);
  const [reportData, setReportData] = useState<{ critique: Critique | null; recommendations: JobRecommendation[] | null; interviewPrep: InterviewPrep | null } | null>(null);

  const guestMode = source === 'guest' || (isGuest && !isAuthenticated);

  const goBack: Route = guestMode ? { name: 'guest' } : { name: 'dashboard', section: 'resumes' };

  // Print fires only after the report data lands in the DOM, then resets so the
  // button can be used again without a stale/leftover print dialog trigger.
  useEffect(() => {
    if (!reportData) return;
    window.print();
    const reset = () => setReportData(null);
    window.addEventListener('afterprint', reset, { once: true });
    return () => window.removeEventListener('afterprint', reset);
  }, [reportData]);

  const handleDownloadReport = async () => {
    if (!result) return;
    if (guestMode) {
      setReportData({ critique: null, recommendations: null, interviewPrep: null });
      return;
    }
    setPreparingReport(true);
    try {
      const [critique, recommend, interviewPrep] = await Promise.all([
        api.critique(result.result_id, '').catch(() => null),
        api.recommend(result.result_id).catch(() => null),
        api.interviewPrep(result.result_id, '').catch(() => null),
      ]);
      setReportData({ critique, recommendations: recommend?.recommendations ?? null, interviewPrep });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not prepare the report.';
      toast(msg, 'error');
    } finally {
      setPreparingReport(false);
    }
  };

  if (!result) {
    return (
      <div className="min-h-screen bg-sky-50/40 flex items-center justify-center p-6">
        <div className="text-center max-w-md animate-fade-in">
          <div className="h-14 w-14 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
            <FileText size={26} className="text-slate-400" />
          </div>
          <h2 className="text-lg font-semibold text-slate-900">No resume result found</h2>
          <p className="text-slate-500 text-sm mt-2">Your session may have expired or no resume has been analysed yet.</p>
          <Button className="mt-5" onClick={() => navigate(guestMode ? { name: 'guest' } : { name: 'dashboard', section: 'upload' })}>
            {guestMode ? 'Back to Guest Upload' : 'Upload a Resume'}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <>
    <div className="min-h-screen bg-sky-50/40 print:hidden">
      {/* Top bar */}
      <header className="sticky top-0 z-40 h-16 border-b border-slate-200 bg-white/90 backdrop-blur-md flex items-center px-4 md:px-6">
        <button
          onClick={() => navigate(goBack)}
          className="h-9 px-3 rounded-lg hover:bg-slate-100 text-slate-600 hover:text-slate-900 text-sm flex items-center gap-1.5 transition-colors"
        >
          <ArrowLeft size={16} />
          <span className="hidden sm:inline">{guestMode ? 'Back' : 'Dashboard'}</span>
        </button>
        <button
          onClick={() => navigate(goBack)}
          className="flex items-center gap-2.5 ml-3 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 rounded-lg"
        >
          <Logo size="sm" />
          <span className="text-base font-bold text-slate-900 tracking-tight hidden sm:inline">ResumeAI</span>
        </button>
        <div className="ml-auto flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={handleDownloadReport} loading={preparingReport} icon={<Download size={15} />}>
            <span className="hidden sm:inline">Download Report</span>
            <span className="sm:hidden">Report</span>
          </Button>
          {!guestMode && (
            <Button variant="outline" size="sm" onClick={() => navigate({ name: 'dashboard', section: 'upload' })} icon={<FileText size={15} />}>
              <span className="hidden sm:inline">New Upload</span>
              <span className="sm:hidden">New</span>
            </Button>
          )}
          {guestMode && (
            <Button size="sm" onClick={() => navigate({ name: 'landing' })} icon={<UserPlus size={15} />}>
              <span className="hidden sm:inline">Sign Up</span>
              <span className="sm:hidden">Sign Up</span>
            </Button>
          )}
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-4 md:px-6 py-6">
        {/* Offline demo banner */}
        {result.is_demo && (
          <div className="mb-6 rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 flex items-center gap-2.5 text-sm text-amber-800 animate-fade-in">
            <PlayCircle size={16} className="shrink-0" />
            <span>Offline Demo Mode — this is sample data, not a live analysis of an uploaded resume.</span>
          </div>
        )}

        {/* Guest banner */}
        {guestMode && (
          <div className="mb-6 rounded-xl bg-sky-50 border border-sky-200 px-4 py-3 flex items-center justify-between gap-3 animate-fade-in">
            <div className="flex items-center gap-2.5 text-sm text-sky-800">
              <UserPlus size={16} className="shrink-0" />
              <span>Create an account to save your results and access history.</span>
            </div>
            <Button size="sm" onClick={() => navigate({ name: 'landing' })}>Create account</Button>
          </div>
        )}

        {/* Title */}
        <div className="mb-6">
          <h1 className="text-2xl md:text-3xl font-bold text-slate-900">Resume Analysis Results</h1>
          <p className="text-slate-500 mt-1 text-sm">
            {result.parsed_data.personal_info.name || 'Candidate'}
            {result.uploaded_at && ` · analysed ${new Date(result.uploaded_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}`}
          </p>
        </div>

        {/* Tab navigation */}
        <div className="mb-6 -mx-4 px-4 md:mx-0 md:px-0 overflow-x-auto">
          <div role="tablist" aria-label="Resume analysis sections" className="flex gap-1 bg-white border border-slate-200 rounded-xl p-1 w-full md:w-auto md:inline-flex shadow-sm">
            {TABS.map((t) => {
              const Icon = t.icon;
              const active = tab === t.key;
              return (
                <button
                  key={t.key}
                  onClick={() => setTab(t.key)}
                  role="tab"
                  id={`tab-${t.key}`}
                  aria-selected={active}
                  aria-controls={`tabpanel-${t.key}`}
                  className={`flex-1 md:flex-none inline-flex items-center justify-center gap-2 px-3 md:px-4 py-2.5 rounded-lg text-sm font-medium transition-all whitespace-nowrap focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 ${
                    active ? 'bg-sky-600 text-white shadow-md shadow-sky-600/20' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-50'
                  }`}
                >
                  <Icon size={16} aria-hidden="true" />
                  {t.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Tab content */}
        <div key={tab} id={`tabpanel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`} className="animate-fade-in pb-12">
          {tab === 'summary' && <SummaryTab parsed={result.parsed_data} profile={result.profile} />}
          {tab === 'traits' && <TraitsTab profile={result.profile} />}
          {tab === 'critique' && (guestMode
            ? <LockedFeatureCard label="Critique" onSignUp={() => navigate({ name: 'landing' })} />
            : <CritiqueTab resultId={result.result_id} />)}
          {tab === 'improve' && (guestMode
            ? <LockedFeatureCard label="Fix My Resume" onSignUp={() => navigate({ name: 'landing' })} />
            : <ImproveTab resultId={result.result_id} candidateName={result.parsed_data.personal_info.name} />)}
          {tab === 'letter' && (guestMode
            ? <LockedFeatureCard label="Cover Letter" onSignUp={() => navigate({ name: 'landing' })} />
            : <CoverLetterTab resultId={result.result_id} candidateName={result.parsed_data.personal_info.name} />)}
          {tab === 'jobs' && (guestMode
            ? <LockedFeatureCard label="Job Matches" onSignUp={() => navigate({ name: 'landing' })} />
            : <JobsTab resultId={result.result_id} />)}
          {tab === 'interview' && (guestMode
            ? <LockedFeatureCard label="Interview Prep" onSignUp={() => navigate({ name: 'landing' })} />
            : <InterviewPrepTab resultId={result.result_id} />)}
          {tab === 'chatbot' && (guestMode
            ? <LockedFeatureCard label="Chatbot" onSignUp={() => navigate({ name: 'landing' })} />
            : <ChatbotTab resultId={result.result_id} />)}
        </div>
      </div>
    </div>
    {reportData && (
      <PrintReport
        result={result}
        critique={reportData.critique}
        recommendations={reportData.recommendations}
        interviewPrep={reportData.interviewPrep}
        guestMode={guestMode}
      />
    )}
    </>
  );
}
