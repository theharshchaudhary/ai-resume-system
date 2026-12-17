import { useEffect, useRef, useState } from 'react';
import { Sparkles, Code2, Users, Lightbulb } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { Card, CardBody } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import { Skeleton, SkeletonText } from '@/components/ui/Skeleton';
import type { InterviewPrep, InterviewQuestion } from '@/types';

interface InterviewPrepTabProps {
  resultId: number;
}

function QuestionList({ questions }: { questions: InterviewQuestion[] }) {
  return (
    <div className="space-y-3">
      {questions.map((q, i) => (
        <div key={i} className="rounded-xl bg-white border border-slate-200 p-4 shadow-sm">
          <p className="text-sm font-medium text-slate-900 leading-snug">{q.question}</p>
          {q.key_points && (
            <div className="flex items-start gap-1.5 mt-2.5 pt-2.5 border-t border-slate-100">
              <Lightbulb size={13} className="text-slate-400 mt-0.5 shrink-0" />
              <p className="text-xs text-slate-500 leading-relaxed">{q.key_points}</p>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

export function InterviewPrepTab({ resultId }: InterviewPrepTabProps) {
  const [jd, setJd] = useState('');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [prep, setPrep] = useState<InterviewPrep | null>(null);
  const { toast } = useToast();
  const initialLoad = useRef(false);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => { mountedRef.current = false; };
  }, []);

  const fetchPrep = async (jobDescription: string, showLoader = true) => {
    if (showLoader) setLoading(true);
    else setGenerating(true);
    try {
      const data = await api.interviewPrep(resultId, jobDescription);
      if (mountedRef.current) setPrep(data);
    } catch (err) {
      if (!mountedRef.current) return;
      const msg = err instanceof ApiError ? err.detail : 'Could not generate interview questions. Make sure the backend is running.';
      toast(msg, 'error');
    } finally {
      if (mountedRef.current) {
        setLoading(false);
        setGenerating(false);
      }
    }
  };

  useEffect(() => {
    if (initialLoad.current) return;
    initialLoad.current = true;
    fetchPrep('', true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resultId]);

  const handleGenerate = () => {
    fetchPrep(jd.trim(), false);
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardBody>
          <div className="flex flex-col gap-3">
            <Textarea
              value={jd}
              onChange={(e) => setJd(e.target.value)}
              placeholder="Paste a target job description to tailor the questions (optional)..."
              rows={4}
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-slate-500">
                {jd.trim() ? 'Questions will be tailored to this role.' : 'Showing questions based on your resume alone — paste a JD to target a specific role.'}
              </p>
              <Button onClick={handleGenerate} loading={generating} icon={<Sparkles size={16} />}>
                {jd.trim() ? 'Generate Targeted Questions' : 'Regenerate Questions'}
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>

      {loading ? (
        <div className="grid md:grid-cols-2 gap-4">
          {[0, 1].map((i) => (
            <Card key={i} className="p-4">
              <Skeleton className="h-6 w-40 mb-3" />
              <div className="space-y-3">
                {Array.from({ length: 3 }).map((_, j) => (
                  <div key={j}>
                    <Skeleton className="h-4 w-full mb-2" />
                    <SkeletonText lines={2} />
                  </div>
                ))}
              </div>
            </Card>
          ))}
        </div>
      ) : prep ? (
        <>
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <span>Tailored for a</span>
            <Badge color="blue">{prep.candidate_level}</Badge>
            <span>candidate</span>
          </div>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Code2 size={16} className="text-sky-600" />
                <h3 className="font-semibold text-slate-900 text-sm">Technical Questions</h3>
              </div>
              {prep.technical.length > 0 ? (
                <QuestionList questions={prep.technical} />
              ) : (
                <p className="text-sm text-slate-500 italic py-4 text-center">No technical questions generated.</p>
              )}
            </div>
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Users size={16} className="text-purple-500" />
                <h3 className="font-semibold text-slate-900 text-sm">Behavioral Questions</h3>
              </div>
              {prep.behavioral.length > 0 ? (
                <QuestionList questions={prep.behavioral} />
              ) : (
                <p className="text-sm text-slate-500 italic py-4 text-center">No behavioral questions generated.</p>
              )}
            </div>
          </div>
        </>
      ) : (
        <Card className="p-12 text-center">
          <p className="text-slate-500 text-sm">No interview questions available. Try generating again.</p>
        </Card>
      )}
    </div>
  );
}
