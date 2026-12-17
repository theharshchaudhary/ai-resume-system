import { CheckCircle2, CircleDashed, XCircle } from 'lucide-react';
import { Card, CardBody } from '@/components/ui/Card';
import { ScoreCircle } from '@/components/ui/ScoreCircle';
import type { AtsMatch, MatchItem } from '@/types';

function Row({ item, kind }: { item: MatchItem; kind: 'matched' | 'partial' | 'missing' }) {
  const Icon = kind === 'matched' ? CheckCircle2 : kind === 'partial' ? CircleDashed : XCircle;
  const color = kind === 'matched' ? 'text-emerald-500' : kind === 'partial' ? 'text-amber-500' : 'text-red-400';
  return (
    <li className="flex items-start gap-2 text-sm">
      <Icon size={16} className={`${color} mt-0.5 shrink-0`} aria-hidden="true" />
      <span className={kind === 'missing' ? 'text-slate-500' : 'text-slate-700'}>
        {item.requirement}
        {item.optional && <span className="ml-1.5 text-[10px] uppercase tracking-wide text-slate-400">nice to have</span>}
      </span>
    </li>
  );
}

/** The single "ATS match %" for a resume against a job description, with the
 * checklist that explains it. */
export function AtsMatchCard({ match, againstOwnJd }: { match: AtsMatch; againstOwnJd: boolean }) {
  const found = match.matched.length;
  return (
    <Card>
      <CardBody className="flex flex-col md:flex-row gap-6 md:gap-8 items-center md:items-start">
        <div className="shrink-0 text-center">
          <ScoreCircle score={match.score} size={160} thickness={12} label="% ATS match" sublabel={match.verdict} />
        </div>
        <div className="flex-1 min-w-0 w-full">
          <h3 className="font-semibold text-slate-900">
            {found} of {match.total} requirements found
            {match.partial.length > 0 && <span className="text-slate-500 font-normal">, {match.partial.length} partly</span>}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            {againstOwnJd ? 'Against the job description you pasted.' : 'Against the closest job in the built-in list. Paste a real job ad above for your target role.'}
            {' '}Same resume and same job description always give the same score, so edit your resume and re-check to see it move.
          </p>
          <ul className="mt-4 grid sm:grid-cols-2 gap-x-6 gap-y-2">
            {match.matched.map((m, i) => <Row key={`m${i}`} item={m} kind="matched" />)}
            {match.partial.map((m, i) => <Row key={`p${i}`} item={m} kind="partial" />)}
            {match.missing.map((m, i) => <Row key={`x${i}`} item={m} kind="missing" />)}
          </ul>
        </div>
      </CardBody>
    </Card>
  );
}
