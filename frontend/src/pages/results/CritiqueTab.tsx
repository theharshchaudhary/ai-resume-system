import { useEffect, useRef, useState } from 'react';
import { Search, AlertTriangle, AlertCircle, CheckCircle2, Lightbulb } from 'lucide-react';
import { AtsMatchCard } from '@/components/results/AtsMatchCard';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { Card, CardBody } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Input';
import { rememberJd } from '@/lib/download';
import { Skeleton, SkeletonText } from '@/components/ui/Skeleton';
import type { Critique, CritiqueItem } from '@/types';

interface CritiqueTabProps {
  resultId: number;
}

type Level = 'high' | 'medium' | 'low';

const LEVEL_META: Record<Level, { title: string; color: string; text: string; border: string; icon: typeof AlertTriangle; badge: string }> = {
  high: { title: 'High Priority', color: 'bg-red-50/60 border-red-200', text: 'text-red-600', border: 'border-red-200', icon: AlertTriangle, badge: 'bg-red-50 text-red-700 border border-red-200' },
  medium: { title: 'Medium Priority', color: 'bg-amber-50/60 border-amber-200', text: 'text-amber-600', border: 'border-amber-200', icon: AlertCircle, badge: 'bg-amber-50 text-amber-700 border border-amber-200' },
  low: { title: 'Low Priority', color: 'bg-emerald-50/60 border-emerald-200', text: 'text-emerald-600', border: 'border-emerald-200', icon: CheckCircle2, badge: 'bg-emerald-50 text-emerald-700 border border-emerald-200' },
};

export function CritiqueTab({ resultId }: CritiqueTabProps) {
  const [jd, setJd] = useState('');
  const [loading, setLoading] = useState(true);
  const [analysing, setAnalysing] = useState(false);
  const [critique, setCritique] = useState<Critique | null>(null);
  const [usedJd, setUsedJd] = useState(false);
  const { toast } = useToast();
  const initialLoad = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  const fetchCritique = async (jobDescription: string, showLoader = true) => {
    if (showLoader) setLoading(true);
    else setAnalysing(true);
    try {
      const data = await api.critique(resultId, jobDescription);
      if (mountedRef.current) {
        setCritique(data);
        setUsedJd(Boolean(jobDescription));
      }
    } catch (err) {
      if (!mountedRef.current) return;
      const msg = err instanceof ApiError ? err.detail : 'Could not load critique. Make sure the backend is running.';
      toast(msg, 'error');
    } finally {
      if (mountedRef.current) {
        setLoading(false);
        setAnalysing(false);
      }
    }
  };

  // auto-call on load with empty JD
  useEffect(() => {
    if (initialLoad.current) return;
    initialLoad.current = true;
    fetchCritique('', true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resultId]);

  const handleAnalyse = () => {
    rememberJd(jd);
    fetchCritique(jd.trim(), false);
  };

  const levels: Level[] = ['high', 'medium', 'low'];

  return (
    <div className="space-y-6">
      {/* JD input */}
      <Card>
        <CardBody>
          <div className="flex flex-col gap-3">
            <Textarea
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="Paste a job description to get targeted feedback..."
              rows={5}
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-slate-500">
                {jd.trim() ? 'Targeted gaps based on this job description.' : 'Showing general gaps — paste a JD for targeted feedback.'}
              </p>
              <Button onClick={handleAnalyse} loading={analysing} icon={<Search size={16} />}>
                {jd.trim() ? 'Analyse Against JD' : 'Refresh General Gaps'}
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>

      {loading ? (
        <div className="grid md:grid-cols-3 gap-4">
          {levels.map((l) => (
            <Card key={l} className="p-4">
              <Skeleton className="h-6 w-28 mb-3" />
              <div className="space-y-3">
                {Array.from({ length: 2 }).map((_, i) => (
                  <div key={i}>
                    <Skeleton className="h-4 w-full mb-2" />
                    <SkeletonText lines={2} />
                  </div>
                ))}
              </div>
            </Card>
          ))}
        </div>
      ) : critique ? (
        <>
        {critique.match && critique.match.total > 0 && (
          <AtsMatchCard match={critique.match} againstOwnJd={usedJd} />
        )}
        <div className="grid md:grid-cols-3 gap-4">
          {levels.map((level) => {
            const meta = LEVEL_META[level];
            const Icon = meta.icon;
            const gaps = critique.gaps[level] || [];
            const suggestions = critique.suggestions[level] || [];
            return (
              <div key={level} className={`rounded-2xl border p-4 ${meta.color}`}>
                <div className="flex items-center gap-2 mb-4">
                  <Icon size={18} className={meta.text} />
                  <h3 className="font-semibold text-slate-900 text-sm">{meta.title}</h3>
                  <span className={`ml-auto text-[11px] rounded-full px-2 py-0.5 ${meta.badge}`}>{gaps.length}</span>
                </div>
                <div className="space-y-3">
                  {gaps.length === 0 ? (
                    <p className="text-sm text-slate-500 italic py-4 text-center">No gaps found for this requirement level</p>
                  ) : (
                    gaps.map((g: CritiqueItem, i) => (
                      <div key={i} className={`rounded-xl bg-white border ${meta.border} p-3 shadow-sm`}>
                        <div className="flex items-start justify-between gap-2 mb-1.5">
                          <p className="text-sm font-medium text-slate-900 leading-snug">{g.requirement}</p>
                          {g.optional && <span className="shrink-0 text-[10px] uppercase tracking-wide text-slate-400">nice to have</span>}
                        </div>
                        <div className="flex items-center gap-2 mb-1">
                          <div className="flex-1 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                            <div className={`h-full rounded-full ${meta.text.replace('text', 'bg')}`} style={{ width: `${Math.round(g.similarity * 100)}%` }} />
                          </div>
                          <span className={`text-xs font-semibold ${meta.text}`}>{Math.round(g.similarity * 100)}% found</span>
                        </div>
                        {suggestions[i] && (
                          <div className="flex items-start gap-1.5 mt-2 pt-2 border-t border-slate-100">
                            <Lightbulb size={13} className="text-slate-400 mt-0.5 shrink-0" />
                            <p className="text-xs text-slate-500 leading-relaxed">{suggestions[i]}</p>
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
        </>
      ) : (
        <Card className="p-12 text-center">
          <p className="text-slate-500 text-sm">No critique available. Try analysing again.</p>
        </Card>
      )}
    </div>
  );
}
