import { useState } from 'react';
import { Copy, Download, Mail } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { lastJd, rememberJd, saveBlob, slug } from '@/lib/download';
import { useToast } from '@/context/ToastContext';
import { Card, CardBody } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input, Textarea } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';

interface CoverLetterTabProps {
  resultId: number;
  candidateName?: string;
}

const TONES = [
  { key: 'professional', label: 'Professional' },
  { key: 'friendly', label: 'Friendly' },
  { key: 'confident', label: 'Confident' },
];

export function CoverLetterTab({ resultId, candidateName }: CoverLetterTabProps) {
  const { toast } = useToast();
  const [jd, setJd] = useState(lastJd);
  const [company, setCompany] = useState('');
  const [role, setRole] = useState('');
  const [tone, setTone] = useState('professional');
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [letter, setLetter] = useState('');
  const [ai, setAi] = useState<boolean | null>(null);

  const write = async () => {
    setLoading(true);
    rememberJd(jd);
    try {
      const res = await api.coverLetter(resultId, jd.trim(), company.trim(), role.trim(), tone);
      setLetter(res.text);
      setAi(res.ai);
    } catch (err) {
      toast(err instanceof ApiError ? err.detail : 'Could not write the letter. Is the backend running?', 'error');
    } finally {
      setLoading(false);
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(letter);
      toast('Copied to clipboard', 'success');
    } catch {
      toast('Copy failed: select the text and copy it yourself.', 'error');
    }
  };

  const download = async () => {
    setDownloading(true);
    try {
      const blob = await api.coverLetterDocx(resultId, letter);
      saveBlob(blob, `${slug(candidateName || '', 'my')}-cover-letter.docx`);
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
            <h2 className="text-lg font-semibold text-slate-900">Cover letter</h2>
            <p className="text-sm text-slate-500">Written from your resume and the job post. Only facts from your resume are used.</p>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <Input id="letter-company" label="Company" value={company} onChange={(e) => setCompany(e.target.value)} placeholder="e.g. Example Tech" />
            <Input id="letter-role" label="Job title" value={role} onChange={(e) => setRole(e.target.value)} placeholder="e.g. Junior Backend Developer" />
          </div>
          <Textarea id="letter-jd" label="Job description" rows={5} value={jd} onChange={(e) => setJd(e.target.value)} placeholder="Paste the job post…" />
          <div>
            <p className="text-sm font-medium text-slate-700 mb-1.5">Tone</p>
            <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Tone">
              {TONES.map((t) => (
                <button
                  key={t.key}
                  role="radio"
                  aria-checked={tone === t.key}
                  onClick={() => setTone(t.key)}
                  className={`rounded-full border px-4 py-1.5 text-sm transition ${
                    tone === t.key ? 'border-sky-500 bg-sky-50 text-sky-700' : 'border-slate-300 text-slate-600 hover:border-sky-300'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>
          <Button onClick={write} loading={loading} icon={<Mail size={16} />}>
            {letter ? 'Write again' : 'Write my cover letter'}
          </Button>
          {loading && <p className="text-xs text-slate-500">A local AI can take a minute or two.</p>}
        </CardBody>
      </Card>

      {letter && (
        <Card>
          <CardBody className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Badge color={ai ? 'purple' : 'slate'}>{ai ? 'Written by AI' : 'Template (AI not available)'}</Badge>
                <span className="text-xs text-slate-500">Read it through and fix anything that isn't true.</span>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" icon={<Copy size={14} />} onClick={copy}>
                  Copy
                </Button>
                <Button size="sm" icon={<Download size={14} />} onClick={download} loading={downloading}>
                  Word (.docx)
                </Button>
              </div>
            </div>
            <Textarea rows={18} value={letter} onChange={(e) => setLetter(e.target.value)} aria-label="Cover letter" className="text-sm leading-relaxed" />
          </CardBody>
        </Card>
      )}
    </div>
  );
}
