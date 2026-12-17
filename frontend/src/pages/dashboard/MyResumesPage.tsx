import { useEffect, useState } from 'react';
import { FileText, ChevronRight, Inbox, ChevronLeft, Calendar, GitCompare, X } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { useRouter } from '@/context/RouterContext';
import { useResult } from '@/context/ResultContext';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { SkeletonCard } from '@/components/ui/Skeleton';
import { CompareModal } from './CompareModal';
import type { ResumeListItem, StoredResult, UploadResult } from '@/types';

export function MyResumesPage() {
  const [items, setItems] = useState<ResumeListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loadingResult, setLoadingResult] = useState<number | null>(null);
  const [compareMode, setCompareMode] = useState(false);
  const [selected, setSelected] = useState<number[]>([]);
  const [showCompareModal, setShowCompareModal] = useState(false);
  const { toast } = useToast();
  const { navigate } = useRouter();
  const { setResult } = useResult();

  const toggleCompareMode = () => {
    setCompareMode((m) => !m);
    setSelected([]);
  };

  const toggleSelect = (resultId: number) => {
    setSelected((prev) => {
      if (prev.includes(resultId)) return prev.filter((id) => id !== resultId);
      if (prev.length >= 2) return [prev[1], resultId];
      return [...prev, resultId];
    });
  };

  const load = async (p: number) => {
    setLoading(true);
    try {
      const data = await api.myResumes(p, 10);
      // FIX: backend returns "resumes" not "items", "total_pages" not "pages"
      setItems((data as any).resumes || []);
      setTotalPages((data as any).total_pages || 1);
      setTotal(data.total || 0);
      setPage(data.page || p);
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not connect to server.';
      toast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(1);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const openResume = async (item: any) => {
    if (!item.result_id) {
      toast('No analysis found for this resume.', 'error');
      return;
    }
    setLoadingResult(item.result_id);
    try {
      const res: UploadResult = await api.getResult(item.result_id);
      const stored: StoredResult = {
        result_id: res.result_id,
        resume_id: res.resume_id,
        parsed_data: res.parsed_data,
        profile: res.profile,
        uploaded_at: item.uploaded_at,
      };
      setResult(stored, false);
      navigate({ name: 'results', source: 'history' });
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not load this resume.';
      toast(msg, 'error');
    } finally {
      setLoadingResult(null);
    }
  };

  const comparableCount = items.filter((i: any) => i.result_id).length;

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Resumes</h1>
          <p className="text-slate-500 mt-1 text-sm">
            {compareMode ? 'Select two analysed resumes to compare.' : 'Your previously analysed resumes. Click any to view its full results.'}
          </p>
        </div>
        {!loading && comparableCount >= 2 && (
          <Button
            variant="outline"
            size="sm"
            onClick={toggleCompareMode}
            icon={compareMode ? <X size={15} /> : <GitCompare size={15} />}
          >
            {compareMode ? 'Cancel' : 'Compare'}
          </Button>
        )}
      </div>

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      ) : items.length === 0 ? (
        <Card className="p-12 text-center">
          <div className="flex flex-col items-center">
            <div className="h-16 w-16 rounded-2xl bg-slate-100 flex items-center justify-center mb-4">
              <Inbox size={28} className="text-slate-400" />
            </div>
            <p className="text-slate-800 font-medium">No resumes yet</p>
            <p className="text-slate-500 text-sm mt-1 max-w-sm">Upload your first resume to see it appear here with full analysis results.</p>
            <Button className="mt-5" onClick={() => navigate({ name: 'dashboard', section: 'upload' })} icon={<FileText size={16} />}>
              Upload a Resume
            </Button>
          </div>
        </Card>
      ) : (
        <>
          <p className="text-sm text-slate-500">{total} resume{total === 1 ? '' : 's'} total</p>
          <div className="space-y-3">
            {items.map((item: any) => {
              const isSelected = selected.includes(item.result_id);
              const canSelect = compareMode && !!item.result_id;
              return (
                <Card key={item.id} hover className={`overflow-hidden ${isSelected ? 'border-sky-400 ring-1 ring-sky-400/50' : ''}`}>
                  <button
                    onClick={() => (compareMode ? (canSelect ? toggleSelect(item.result_id) : undefined) : openResume(item))}
                    disabled={loadingResult === item.result_id || (compareMode && !canSelect)}
                    aria-pressed={compareMode ? isSelected : undefined}
                    className="w-full flex items-center gap-4 p-4 text-left disabled:opacity-40"
                  >
                    {compareMode && (
                      <div className={`h-5 w-5 rounded border-2 flex items-center justify-center shrink-0 ${isSelected ? 'bg-sky-600 border-sky-600' : 'border-slate-300'}`}>
                        {isSelected && <span className="h-2 w-2 rounded-sm bg-white" />}
                      </div>
                    )}
                    <div className="h-12 w-12 rounded-xl bg-sky-50 border border-sky-200 flex items-center justify-center shrink-0">
                      <FileText size={22} className="text-sky-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-slate-900 truncate">{item.file_path?.split('/').pop() || 'resume.pdf'}</p>
                      <div className="flex items-center gap-1.5 text-xs text-slate-500 mt-1">
                        <Calendar size={12} />
                        {new Date(item.uploaded_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}
                      </div>
                    </div>
                    {!compareMode && (loadingResult === item.result_id ? (
                      <span className="text-xs text-slate-400 animate-pulse-soft">Loading...</span>
                    ) : (
                      <ChevronRight size={18} className="text-slate-400 shrink-0" />
                    ))}
                  </button>
                </Card>
              );
            })}
          </div>

          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2 pt-2">
              <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => load(page - 1)} icon={<ChevronLeft size={15} />}>
                Prev
              </Button>
              <span className="text-sm text-slate-500 px-3">Page {page} of {totalPages}</span>
              <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => load(page + 1)}>
                Next
                <ChevronRight size={15} />
              </Button>
            </div>
          )}

          {compareMode && (
            <div className="sticky bottom-4 flex items-center justify-between gap-3 rounded-xl bg-white border border-slate-200 shadow-xl px-4 py-3 animate-slide-up">
              <p className="text-sm text-slate-600">
                {selected.length === 0 && 'Select two resumes to compare.'}
                {selected.length === 1 && '1 selected — pick one more.'}
                {selected.length === 2 && '2 selected — ready to compare.'}
              </p>
              <Button size="sm" disabled={selected.length !== 2} onClick={() => setShowCompareModal(true)} icon={<GitCompare size={15} />}>
                Compare Selected
              </Button>
            </div>
          )}
        </>
      )}

      {showCompareModal && selected.length === 2 && (
        <CompareModal
          resultIdFrom={selected[0]}
          resultIdTo={selected[1]}
          onClose={() => setShowCompareModal(false)}
        />
      )}
    </div>
  );
}
