import { ScoreCircle, ScoreBar } from '@/components/ui/ScoreCircle';
import { Card, CardBody, CardHeader } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { SCORE_COLORS, scoreBand } from '@/lib/scores';
import { TRAIT_KEYS, type Profile } from '@/types';
import { Trophy } from 'lucide-react';

export function TraitsTab({ profile }: { profile: Profile }) {
  const s = profile.scores;
  return (
    <div className="space-y-6">
      {/* Composite score */}
      <Card className="overflow-hidden">
        <div className="grid md:grid-cols-[auto_1fr] gap-6 items-center p-6 md:p-8">
          <div className="flex justify-center">
            <ScoreCircle
              score={s.composite}
              size={220}
              label="Composite Score"
              sublabel={s.candidate_level}
            />
          </div>
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <Trophy size={18} className="text-amber-500" />
              <h3 className="font-semibold text-slate-900">Candidate Assessment</h3>
            </div>
            <p className="text-sm text-slate-500 leading-relaxed">
              Your composite score is calculated across five key traits. The candidate level reflects the overall strength of your profile relative to your target role.
            </p>
            <div className="flex flex-wrap gap-2 pt-1">
              <Badge color={scoreBand(s.composite)}>{s.candidate_level || '—'}</Badge>
              <Badge color="slate">Composite: {Math.round(s.composite)}/100</Badge>
            </div>
          </div>
        </div>
      </Card>

      {/* Trait cards */}
      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-500 mb-4">Trait Breakdown</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {TRAIT_KEYS.map((t, i) => {
            const score = s[t.key];
            const band = scoreBand(score);
            const colors = SCORE_COLORS[band];
            return (
              <Card key={t.key} hover className="animate-slide-up" >
                <CardBody>
                  <div className="flex items-start justify-between mb-4">
                    <div>
                      <p className="text-sm text-slate-500">{t.label}</p>
                      <p className={`text-4xl font-bold mt-1 ${colors.text}`}>{Math.round(score)}</p>
                    </div>
                    <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-[11px] font-medium border ${colors.bg} ${colors.text} ${colors.border}`}>
                      {band === 'red' ? 'Developing' : band === 'amber' ? 'Solid' : 'Strong'}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className={`h-full rounded-full progress-fill ${colors.bar}`}
                      style={{ width: `${score}%`, transitionDelay: `${i * 100}ms` }}
                    />
                  </div>
                </CardBody>
              </Card>
            );
          })}
        </div>
      </div>

      {/* Comparison bars */}
      <Card>
        <CardHeader title="All Scores at a Glance" />
        <CardBody className="space-y-4">
          {TRAIT_KEYS.map((t, i) => (
            <ScoreBar key={t.key} score={s[t.key]} label={t.label} delay={i * 80} />
          ))}
        </CardBody>
      </Card>
    </div>
  );
}
