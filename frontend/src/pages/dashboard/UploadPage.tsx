import { useState } from 'react';
import { Info } from 'lucide-react';
import { UploadZone } from '@/components/upload/UploadZone';
import { AnalysisOverlay } from '@/components/upload/AnalysisOverlay';
import { Card } from '@/components/ui/Card';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { useRouter } from '@/context/RouterContext';
import { useResult } from '@/context/ResultContext';
import type { StoredResult } from '@/types';

export function UploadPage() {
  const [loading, setLoading] = useState(false);
  const { toast } = useToast();
  const { navigate } = useRouter();
  const { setResult } = useResult();

  const handleUpload = async (file: File) => {
    setLoading(true);
    try {
      const res = await api.uploadResume(file);
      const stored: StoredResult = {
        result_id: res.result_id,
        resume_id: res.resume_id,
        parsed_data: res.parsed_data,
        profile: res.profile,
        uploaded_at: new Date().toISOString(),
      };
      setResult(stored, false);
      toast('Resume analysed successfully!', 'success');
      navigate({ name: 'results', source: 'upload' });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not connect to server. Make sure the backend is running.';
      toast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Upload New Resume</h1>
        <p className="text-slate-500 mt-1 text-sm">Upload a resume (PDF or Word) to get AI-powered analysis, trait scores and job matches.</p>
      </div>

      <Card className="p-6 md:p-8">
        <UploadZone onUpload={handleUpload} loading={loading} />
      </Card>

      <Card className="p-5 bg-sky-50 border-sky-200">
        <div className="flex gap-3">
          <Info size={18} className="text-sky-600 shrink-0 mt-0.5" />
          <div className="text-sm text-slate-700 space-y-1.5">
            <p className="font-medium text-slate-900">What you'll get</p>
            <ul className="list-disc list-inside text-slate-600 space-y-1">
              <li>A parsed summary of your skills, experience and education</li>
              <li>AI trait scores across 5 dimensions plus a composite score</li>
              <li>Targeted critique against any job description</li>
              <li>Personalised job recommendations</li>
            </ul>
          </div>
        </div>
      </Card>

      <AnalysisOverlay show={loading} />
    </div>
  );
}
