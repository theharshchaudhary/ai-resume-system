export type ScoreBand = 'red' | 'amber' | 'green';

export function scoreBand(score: number): ScoreBand {
  if (score <= 30) return 'red';
  if (score <= 60) return 'amber';
  return 'green';
}

export const SCORE_COLORS: Record<ScoreBand, { text: string; bar: string; bg: string; border: string; ring: string }> = {
  red: {
    text: 'text-red-600',
    bar: 'bg-red-500',
    bg: 'bg-red-50',
    border: 'border-red-200',
    ring: 'stroke-red-500',
  },
  amber: {
    text: 'text-amber-600',
    bar: 'bg-amber-500',
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    ring: 'stroke-amber-500',
  },
  green: {
    text: 'text-emerald-600',
    bar: 'bg-emerald-500',
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    ring: 'stroke-emerald-500',
  },
};

export function scoreColor(score: number): ScoreBand {
  return scoreBand(score);
}

// compatibility badge color (>60 green, 40-60 amber, <40 red)
export function compatBand(percent: number): ScoreBand {
  if (percent > 60) return 'green';
  if (percent >= 40) return 'amber';
  return 'red';
}
