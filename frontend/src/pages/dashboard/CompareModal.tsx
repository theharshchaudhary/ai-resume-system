import { useEffect, useRef, useState } from 'react';
import { X, TrendingUp, TrendingDown, Minus, PlusCircle, MinusCircle } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { Card } from '@/components/ui/Card';
import { Skeleton, SkeletonText } from '@/components/ui/Skeleton';
import { TRAIT_KEYS } from '@/types';
import type { CompareResult } from '@/types';

interface CompareModalProps {
  resultIdFrom: number;
  resultIdTo: number;
  onClose: () => void;
}

function DeltaBadge({ value }: { value: number }) {
  if (value > 0) {
    return <span className="inline-flex items-center gap-1 text-emerald-600 text-sm font-semibold"><TrendingUp size={14} />+{value}</span>;
  }
  if (value < 0) {
    return <span className="inline-flex items-center gap-1 text-red-600 text-sm font-semibold"><TrendingDown size={14} />{value}</span>;
  }
  return <span className="inline-flex items-center gap-1 text-slate-400 text-sm"><Minus size={14} />0</span>;
}

export function CompareModal({ resultIdFrom, resultIdTo, onClose }: CompareModalProps) {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<CompareResult | null>(null);
  const { toast } = useToast();
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      try {
        const result = await api.compareResumes(resultIdFrom, resultIdTo);
        if (active) setData(result);
      } catch (err) {
        const msg = err instanceof ApiError ? err.detail : 'Could not load the comparison.';
        toast(msg, 'error');
        onClose();
      } finally {
        if (active) setLoading(false);
      }
    })();
    closeRef.current?.focus();
    return () => { active = false; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resultIdFrom, resultIdTo]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-[180] bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4 animate-fade-in" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Compare resume versions"
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-2xl max-h-[85vh] overflow-y-auto bg-white border border-slate-200 rounded-2xl shadow-2xl animate-slide-up"
      >
        <div className="sticky top-0 flex items-center justify-between px-5 py-4 border-b border-slate-200 bg-white/95 backdrop-blur">
          <h2 className="text-lg font-semibold text-slate-900">Compare Resume Versions</h2>
          <button
            ref={closeRef}
            onClick={onClose}
            aria-label="Close comparison"
            className="h-9 w-9 rounded-lg hover:bg-slate-100 text-slate-500 hover:text-slate-800 flex items-center justify-center transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-5">
          {loading ? (
            <div className="space-y-4">
              <Skeleton className="h-6 w-40" />
              <SkeletonText lines={6} />
            </div>
          ) : data ? (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-3 text-xs text-slate-500">
                <div>
                  <p className="font-medium text-slate-600">From</p>
                  <p>{new Date(data.from.analysed_at).toLocaleString()}</p>
                </div>
                <div>
                  <p className="font-medium text-slate-600">To</p>
                  <p>{new Date(data.to.analysed_at).toLocaleString()}</p>
                </div>
              </div>

              <div>
                <h3 className="text-sm font-semibold text-slate-800 mb-3">Score Changes</h3>
                <div className="space-y-2">
                  <div className="flex items-center justify-between rounded-lg bg-sky-50 px-3 py-2 border border-sky-200">
                    <span className="text-sm font-medium text-slate-900">Composite (ATS Score)</span>
                    <div className="flex items-center gap-3">
                      <span className="text-sm text-slate-500">{data.from.scores.composite} → {data.to.scores.composite}</span>
                      <DeltaBadge value={data.score_deltas.composite} />
                    </div>
                  </div>
                  {TRAIT_KEYS.map(({ key, label }) => (
                    <div key={key} className="flex items-center justify-between px-3 py-1.5">
                      <span className="text-sm text-slate-500">{label}</span>
                      <div className="flex items-center gap-3">
                        <span className="text-xs text-slate-400">{data.from.scores[key]} → {data.to.scores[key]}</span>
                        <DeltaBadge value={data.score_deltas[key]} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {(data.skills_added.length > 0 || data.skills_removed.length > 0) && (
                <div>
                  <h3 className="text-sm font-semibold text-slate-800 mb-3">Skill Changes</h3>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div>
                      <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-600 mb-2"><PlusCircle size={13} /> Added</p>
                      {data.skills_added.length > 0 ? (
                        <ul className="space-y-1">
                          {data.skills_added.map((s) => <li key={s} className="text-sm text-slate-700">{s}</li>)}
                        </ul>
                      ) : <p className="text-xs text-slate-400 italic">None</p>}
                    </div>
                    <div>
                      <p className="flex items-center gap-1.5 text-xs font-medium text-red-600 mb-2"><MinusCircle size={13} /> Removed</p>
                      {data.skills_removed.length > 0 ? (
                        <ul className="space-y-1">
                          {data.skills_removed.map((s) => <li key={s} className="text-sm text-slate-700">{s}</li>)}
                        </ul>
                      ) : <p className="text-xs text-slate-400 italic">None</p>}
                    </div>
                  </div>
                </div>
              )}

              {data.skills_added.length === 0 && data.skills_removed.length === 0 && (
                <Card className="p-4 text-center">
                  <p className="text-sm text-slate-500">No skill changes detected between these two versions.</p>
                </Card>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
