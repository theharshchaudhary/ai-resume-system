import { Fragment, useRef, useState, type DragEvent } from 'react';
import { ChevronDown, ChevronRight, Download, FileText, Info, Trophy, UploadCloud, X } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { api, ApiError } from '@/lib/api';
import { RESUME_ACCEPT, resumeFileProblem } from '@/lib/files';
import { useToast } from '@/context/ToastContext';
import type { RankResult, RankedCandidate } from '@/types';

const MAX_CVS = 20;

type SortKey = 'rank' | 'name' | 'score';

function scoreColor(score: number) {
  if (score >= 75) return 'bg-emerald-100 text-emerald-800';
  if (score >= 50) return 'bg-amber-100 text-amber-800';
  return 'bg-red-100 text-red-700';
}

/** One CSV cell. Cells starting with = + - @ are prefixed so a spreadsheet won't run them as formulas. */
function csvCell(value: string | number) {
  let s = String(value ?? '');
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return `"${s.replace(/"/g, '""')}"`;
}

function downloadCsv(rows: RankedCandidate[]) {
  const header = ['Rank', 'Name', 'Email', 'Phone', 'Match %', 'Verdict', 'Found', 'Total', 'Missing', 'Partly there', 'File'];
  const lines = rows.map((r) =>
    [r.rank, r.name, r.email, r.phone, r.score, r.verdict, r.found, r.total, r.missing.join('; '), r.partial.join('; '), r.file]
      .map(csvCell)
      .join(','),
  );
  const blob = new Blob(['﻿' + [header.map(csvCell).join(','), ...lines].join('\r\n')], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'ranked-candidates.csv';
  a.click();
  URL.revokeObjectURL(url);
}

export function RecruiterPage() {
  const { toast } = useToast();
  const [jd, setJd] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<RankResult | null>(null);
  const [sort, setSort] = useState<{ key: SortKey; asc: boolean }>({ key: 'rank', asc: true });
  const [open, setOpen] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const addFiles = (list: FileList | null) => {
    if (!list) return;
    const next = [...files];
    for (const f of Array.from(list)) {
      const problem = resumeFileProblem(f);
      if (problem) {
        toast(`${f.name}: ${problem}`, 'error');
        continue;
      }
      if (next.some((x) => x.name === f.name && x.size === f.size)) continue;
      if (next.length >= MAX_CVS) {
        toast(`At most ${MAX_CVS} CVs at a time.`, 'error');
        break;
      }
      next.push(f);
    }
    setFiles(next);
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    addFiles(e.dataTransfer.files);
  };

  const rank = async () => {
    setLoading(true);
    setResult(null);
    try {
      const res = await api.rankCvs(jd, files);
      setResult(res);
      setSort({ key: 'rank', asc: true });
      if (res.failed.length) toast(`${res.failed.length} file(s) could not be read.`, 'error');
    } catch (err) {
      toast(err instanceof ApiError ? err.detail : 'Could not connect to server.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const rows = result
    ? [...result.candidates].sort((a, b) => {
        const d =
          sort.key === 'name'
            ? (a.name || a.file).localeCompare(b.name || b.file)
            : sort.key === 'score'
              ? a.score - b.score
              : a.rank - b.rank;
        return sort.asc ? d : -d;
      })
    : [];

  const sortBy = (key: SortKey) =>
    setSort((s) => (s.key === key ? { key, asc: !s.asc } : { key, asc: key !== 'score' }));
  const arrow = (key: SortKey) => (sort.key === key ? (sort.asc ? ' ▲' : ' ▼') : '');

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Rank CVs</h1>
        <p className="text-slate-500 mt-1 text-sm">
          For recruiters: paste one job description, drop up to {MAX_CVS} CVs, get them ranked by ATS match. Nothing is saved.
        </p>
      </div>

      <Card className="p-6 space-y-5">
        <div>
          <label htmlFor="jd" className="block text-sm font-medium text-slate-800 mb-1.5">
            Job description
          </label>
          <textarea
            id="jd"
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            rows={8}
            placeholder={'Paste the job post. Requirements as bullet points work best, e.g.\n- 1+ year with Python\n- Django or FastAPI\nNice to have\n- Docker'}
            className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500/50"
          />
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-6 text-center transition ${
            dragging ? 'border-sky-500 bg-sky-50' : 'border-slate-300 hover:border-sky-400'
          }`}
        >
          <UploadCloud className="mx-auto text-sky-600" size={28} />
          <p className="mt-2 text-sm font-medium text-slate-800">Drop CVs here or click to choose</p>
          <p className="text-xs text-slate-500">PDF or Word (.docx), up to 5 MB each</p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept={RESUME_ACCEPT}
            className="hidden"
            onChange={(e) => {
              addFiles(e.target.files);
              e.target.value = '';
            }}
          />
        </div>

        {files.length > 0 && (
          <ul className="flex flex-wrap gap-2">
            {files.map((f) => (
              <li key={f.name + f.size} className="flex items-center gap-1.5 rounded-full bg-slate-100 pl-3 pr-1 py-1 text-xs text-slate-700">
                <FileText size={12} />
                {f.name}
                <button
                  aria-label={`Remove ${f.name}`}
                  onClick={() => setFiles(files.filter((x) => x !== f))}
                  className="rounded-full p-1 hover:bg-slate-200"
                >
                  <X size={12} />
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <Button onClick={rank} loading={loading} disabled={!files.length || jd.trim().length < 30} icon={<Trophy size={16} />}>
            Rank {files.length || ''} CV{files.length === 1 ? '' : 's'}
          </Button>
          {files.length > 0 && (
            <Button variant="ghost" onClick={() => setFiles([])}>
              Clear files
            </Button>
          )}
          {jd.trim().length > 0 && jd.trim().length < 30 && <span className="text-xs text-slate-500">Paste the full job description.</span>}
        </div>
      </Card>

      {result && (
        <Card className="p-0 overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 p-5 border-b border-slate-200">
            <div>
              <h2 className="font-semibold text-slate-900">Ranking</h2>
              <p className="text-xs text-slate-500">
                {result.candidates.length} CV{result.candidates.length === 1 ? '' : 's'} checked against {result.requirements.length} requirements
              </p>
            </div>
            <Button variant="outline" size="sm" icon={<Download size={14} />} onClick={() => downloadCsv(rows)} disabled={!rows.length}>
              Download CSV
            </Button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3 w-16 cursor-pointer select-none" onClick={() => sortBy('rank')}>#{arrow('rank')}</th>
                  <th className="px-4 py-3 cursor-pointer select-none" onClick={() => sortBy('name')}>Candidate{arrow('name')}</th>
                  <th className="px-4 py-3 cursor-pointer select-none" onClick={() => sortBy('score')}>Match{arrow('score')}</th>
                  <th className="px-4 py-3 hidden md:table-cell">Found</th>
                  <th className="px-4 py-3 hidden lg:table-cell">Missing</th>
                  <th className="px-4 py-3 w-8" />
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => {
                  const isOpen = open === r.file;
                  return (
                    <Fragment key={r.file}>
                      <tr
                        onClick={() => setOpen(isOpen ? null : r.file)}
                        className="border-t border-slate-100 hover:bg-slate-50 cursor-pointer"
                      >
                        <td className="px-4 py-3 font-semibold text-slate-700">{r.rank}</td>
                        <td className="px-4 py-3">
                          <div className="font-medium text-slate-900">{r.name || r.file}</div>
                          <div className="text-xs text-slate-500">{r.email || r.file}</div>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${scoreColor(r.score)}`}>{r.score}%</span>
                          <div className="text-xs text-slate-500 mt-1">{r.verdict}</div>
                        </td>
                        <td className="px-4 py-3 hidden md:table-cell text-slate-700">
                          {r.found} / {r.total}
                        </td>
                        <td className="px-4 py-3 hidden lg:table-cell text-xs text-slate-600 max-w-xs truncate">
                          {r.missing.join(', ') || '—'}
                        </td>
                        <td className="px-4 py-3 text-slate-400">{isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}</td>
                      </tr>
                      {isOpen && (
                        <tr className="bg-slate-50/60">
                          <td colSpan={6} className="px-6 py-4">
                            <div className="grid gap-4 md:grid-cols-3 text-xs">
                              <Detail title="Found" items={r.matched} tone="text-emerald-700" />
                              <Detail title="Partly there" items={r.partial} tone="text-amber-700" />
                              <Detail title="Missing" items={r.missing} tone="text-red-700" />
                            </div>
                            <div className="mt-3 text-xs text-slate-600">
                              {r.phone && <span className="mr-4">Phone: {r.phone}</span>}
                              <span className="mr-4">Jobs listed: {r.experience_count}</span>
                              <span>File: {r.file}</span>
                            </div>
                            {r.skills.length > 0 && (
                              <div className="mt-2 flex flex-wrap gap-1.5">
                                {r.skills.map((s) => (
                                  <span key={s} className="rounded-full bg-white border border-slate-200 px-2 py-0.5 text-xs text-slate-600">
                                    {s}
                                  </span>
                                ))}
                              </div>
                            )}
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>

          {result.failed.length > 0 && (
            <div className="border-t border-slate-200 p-5 text-sm">
              <p className="font-medium text-red-700 mb-1">Could not read</p>
              <ul className="space-y-0.5 text-slate-600">
                {result.failed.map((f) => (
                  <li key={f.file}>
                    <span className="font-medium">{f.file}</span>: {f.error}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}

      <Card className="p-5 bg-sky-50 border-sky-200">
        <div className="flex gap-3">
          <Info size={18} className="text-sky-600 shrink-0 mt-0.5" />
          <p className="text-sm text-slate-600">
            The score is the share of the job's requirements found in each CV (nice-to-have items count half). It doesn't use AI, so the same
            CVs always get the same ranking. Use it to shortlist, then read the CVs.
          </p>
        </div>
      </Card>
    </div>
  );
}

function Detail({ title, items, tone }: { title: string; items: string[]; tone: string }) {
  return (
    <div>
      <p className={`font-semibold mb-1 ${tone}`}>
        {title} ({items.length})
      </p>
      {items.length ? (
        <ul className="list-disc list-inside space-y-0.5 text-slate-700">
          {items.map((i) => (
            <li key={i}>{i}</li>
          ))}
        </ul>
      ) : (
        <p className="text-slate-400">None</p>
      )}
    </div>
  );
}
