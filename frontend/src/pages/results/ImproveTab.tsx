import { useState } from 'react';
import { AlertTriangle, Download, Lightbulb, RotateCcw, Wand2 } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { lastJd, rememberJd, saveBlob, slug } from '@/lib/download';
import { useToast } from '@/context/ToastContext';
import { Card, CardBody } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';
import type { ImproveResult } from '@/types';

interface ImproveTabProps {
  resultId: number;
  candidateName?: string;
}

export function ImproveTab({ resultId, candidateName }: ImproveTabProps) {
  const { toast } = useToast();
  const [jd, setJd] = useState(lastJd);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [result, setResult] = useState<ImproveResult | null>(null);
  const [summary, setSummary] = useState('');
  const [texts, setTexts] = useState<Record<string, string>>({});

  const run = async () => {
    setLoading(true);
    rememberJd(jd);
    try {
      const data = await api.improveResume(resultId, jd.trim());
      setResult(data);
      setSummary(data.summary);
      setTexts(Object.fromEntries(data.items.map((i) => [i.id, i.after.join('\n')])));
    } catch (err) {
      toast(err instanceof ApiError ? err.detail : 'Could not improve the resume. Is the backend running?', 'error');
    } finally {
      setLoading(false);
    }
  };

  const download = async () => {
    if (!result) return;
    setDownloading(true);
    try {
      const entries = Object.entries(texts).map(([id, text]) => ({ id, text }));
      const blob = await api.improvedResumeDocx(resultId, summary, entries);
      saveBlob(blob, `${slug(candidateName || '')}-resume.docx`);
    } catch (err) {
      toast(err instanceof ApiError ? err.detail : 'Could not build the Word file.', 'error');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardBody className="space-y-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Fix my resume</h2>
            <p className="text-sm text-slate-500">
              Rewrites your experience and project bullets with stronger verbs and a clear summary. Edit anything, then download it as a Word file.
            </p>
          </div>
          <Textarea
            id="improve-jd"
            label="Job description (optional: tailors the wording to this job)"
            rows={4}
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            placeholder="Paste the job post you're applying for…"
          />
          <Button onClick={run} loading={loading} icon={<Wand2 size={16} />}>
            {result ? 'Rewrite again' : 'Improve my resume'}
          </Button>
          {loading && <p className="text-xs text-slate-500">A local AI can take a minute or two.</p>}
        </CardBody>
      </Card>

      {result && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Badge color={result.ai ? 'purple' : 'slate'}>{result.ai ? 'Rewritten by AI' : 'Quick rules (AI not available)'}</Badge>
              <span className="text-xs text-slate-500">Check every line: keep only what's true.</span>
            </div>
            <Button onClick={download} loading={downloading} icon={<Download size={16} />}>
              Download Word (.docx)
            </Button>
          </div>

          {result.missing.length > 0 && (
            <Card className="p-5 bg-amber-50 border-amber-200">
              <div className="flex gap-3">
                <AlertTriangle size={18} className="text-amber-600 shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium text-slate-900">The job asks for things your resume doesn't show</p>
                  <ul className="list-disc list-inside text-slate-700 mt-1 space-y-0.5">
                    {result.missing.map((m) => (
                      <li key={m}>{m}</li>
                    ))}
                  </ul>
                  <p className="text-xs text-slate-500 mt-2">If you have done any of these, add them in your own words. If not, don't claim them.</p>
                </div>
              </div>
            </Card>
          )}

          <Card>
            <CardBody className="space-y-2">
              <h3 className="font-semibold text-slate-900">Summary</h3>
              <Textarea rows={3} value={summary} onChange={(e) => setSummary(e.target.value)} aria-label="Summary" />
            </CardBody>
          </Card>

          {result.items.map((item) => (
            <Card key={item.id}>
              <CardBody className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-semibold text-slate-900">{item.title}</h3>
                  <Badge color="slate">{item.section === 'experience' ? 'Experience' : 'Project'}</Badge>
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-1.5">Before</p>
                    <ul className="list-disc list-inside space-y-1 text-sm text-slate-600">
                      {item.before.map((b, i) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <div className="flex items-center justify-between mb-1.5">
                      <p className="text-xs font-semibold uppercase tracking-wide text-emerald-600">After (one bullet per line)</p>
                      {texts[item.id] !== item.after.join('\n') && (
                        <button
                          onClick={() => setTexts({ ...texts, [item.id]: item.after.join('\n') })}
                          className="flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800"
                        >
                          <RotateCcw size={12} /> Undo edits
                        </button>
                      )}
                    </div>
                    <Textarea
                      rows={Math.max(3, item.after.reduce((n, b) => n + Math.ceil(b.length / 60), 0) + 1)}
                      value={texts[item.id] ?? ''}
                      onChange={(e) => setTexts({ ...texts, [item.id]: e.target.value })}
                      aria-label={`Improved bullets for ${item.title}`}
                      className="text-sm"
                    />
                  </div>
                </div>
                {item.tips.map((t) => (
                  <p key={t} className="flex items-start gap-1.5 text-xs text-slate-500">
                    <Lightbulb size={13} className="text-amber-500 mt-0.5 shrink-0" />
                    {t}
                  </p>
                ))}
              </CardBody>
            </Card>
          ))}

          {result.items.length === 0 && (
            <p className="text-sm text-slate-500">No experience or project text was found to rewrite. The Word file will still include your summary, skills and education.</p>
          )}
        </>
      )}
    </div>
  );
}
