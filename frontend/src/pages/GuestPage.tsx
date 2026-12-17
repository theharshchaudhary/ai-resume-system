import { useState } from 'react';
import { ArrowLeft, RotateCcw, PlayCircle } from 'lucide-react';
import { UploadZone } from '@/components/upload/UploadZone';
import { AnalysisOverlay } from '@/components/upload/AnalysisOverlay';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Logo } from '@/components/ui/Logo';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { useRouter } from '@/context/RouterContext';
import { useResult } from '@/context/ResultContext';
import { DEMO_GUEST_RESULT } from '@/data/demoGuestResult';
import type { StoredResult } from '@/types';

export function GuestPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastFile, setLastFile] = useState<File | null>(null);
  const { toast } = useToast();
  const { navigate } = useRouter();
  const { setResult } = useResult();

  const handleUpload = async (file: File) => {
    setLoading(true);
    setError(null);
    setLastFile(file);
    try {
      const res = await api.guestAnalyse(file);
      const stored: StoredResult = {
        result_id: res.result_id,
        resume_id: res.resume_id,
        parsed_data: res.parsed_data,
        profile: res.profile,
        uploaded_at: new Date().toISOString(),
      };
      setResult(stored, true);
      toast('Resume analysed!', 'success');
      navigate({ name: 'results', source: 'guest' });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not connect to server. Make sure the backend is running.';
      setError(msg);
      toast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleViewDemo = () => {
    setResult({ ...DEMO_GUEST_RESULT, uploaded_at: new Date().toISOString() }, true);
    navigate({ name: 'results', source: 'guest' });
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-sky-50 to-white relative overflow-hidden">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 h-96 w-96 rounded-full bg-sky-300/25 blur-3xl" />
        <div className="absolute -bottom-40 -left-40 h-96 w-96 rounded-full bg-blue-200/30 blur-3xl" />
      </div>

      <div className="relative max-w-2xl mx-auto px-4 py-10 md:py-16">
        {/* Header */}
        <div className="text-center mb-8">
          <button
            onClick={() => navigate({ name: 'home' })}
            className="inline-flex items-center gap-2.5 mb-4 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 rounded-lg"
          >
            <Logo size="lg" />
            <span className="text-xl font-bold text-slate-900 tracking-tight">ResumeAI</span>
          </button>
          <h1 className="text-2xl md:text-3xl font-bold text-slate-900">Guest Resume Analysis</h1>
          <p className="text-slate-500 mt-2 text-sm max-w-md mx-auto">
            Try ResumeAI without creating an account. Upload a resume (PDF or Word) and get instant AI analysis.
          </p>
        </div>

        <Card className="p-6 md:p-8">
          <UploadZone onUpload={handleUpload} loading={loading} title="Drop your resume here" subtitle="PDF or Word (.docx), up to 5MB" />
        </Card>

        {error && !loading && (
          <Card className="mt-4 p-4 border-red-200 bg-red-50 animate-fade-in">
            <p className="text-sm text-red-700">{error}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {lastFile && (
                <Button size="sm" variant="outline" onClick={() => handleUpload(lastFile)} icon={<RotateCcw size={14} />}>
                  Retry
                </Button>
              )}
              <Button size="sm" variant="outline" onClick={handleViewDemo} icon={<PlayCircle size={14} />}>
                View offline demo instead
              </Button>
            </div>
          </Card>
        )}

        <div className="mt-6 text-center">
          <button
            onClick={() => navigate({ name: 'landing' })}
            className="inline-flex items-center gap-1.5 text-sm text-slate-500 hover:text-sky-600 transition-colors"
          >
            <ArrowLeft size={15} />
            Back to login
          </button>
        </div>
      </div>

      <AnalysisOverlay show={loading} />
    </div>
  );
}
