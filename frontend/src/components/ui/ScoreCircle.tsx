import { useEffect, useState } from 'react';
import { SCORE_COLORS, scoreBand } from '@/lib/scores';

interface ScoreCircleProps {
  score: number;
  size?: number;
  label?: string;
  sublabel?: string;
  thickness?: number;
  animate?: boolean;
}

export function ScoreCircle({ score, size = 220, label, sublabel, thickness = 12, animate = true }: ScoreCircleProps) {
  const band = scoreBand(score);
  const colors = SCORE_COLORS[band];
  const radius = (size - thickness) / 2;
  const circumference = 2 * Math.PI * radius;
  const [offset, setOffset] = useState(circumference);

  useEffect(() => {
    if (animate) {
      const t = setTimeout(() => {
        setOffset(circumference - (score / 100) * circumference);
      }, 100);
      return () => clearTimeout(t);
    }
    setOffset(circumference - (score / 100) * circumference);
  }, [score, circumference, animate]);

  return (
    <div className="flex flex-col items-center" style={{ width: size }}>
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth={thickness}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            strokeWidth={thickness}
            strokeLinecap="round"
            className={colors.ring}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(0.22, 1, 0.36, 1)' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-5xl font-bold ${colors.text}`}>{Math.round(score)}</span>
          {label && <span className="text-xs text-slate-500 mt-1 uppercase tracking-wider">{label}</span>}
        </div>
      </div>
      {sublabel && (
        <div className="mt-3">
          <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-medium border ${colors.bg} ${colors.text} ${colors.border}`}>
            {sublabel}
          </span>
        </div>
      )}
    </div>
  );
}

interface ScoreBarProps {
  score: number;
  label: string;
  delay?: number;
}

export function ScoreBar({ score, label, delay = 0 }: ScoreBarProps) {
  const band = scoreBand(score);
  const colors = SCORE_COLORS[band];
  const [width, setWidth] = useState(0);

  useEffect(() => {
    const t = setTimeout(() => setWidth(score), 100 + delay);
    return () => clearTimeout(t);
  }, [score, delay]);

  return (
    <div className="flex items-center gap-3">
      <div className="flex-1">
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-sm text-slate-600">{label}</span>
          <span className={`text-sm font-semibold ${colors.text}`}>{Math.round(score)}</span>
        </div>
        <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
          <div
            className={`h-full rounded-full progress-fill ${colors.bar}`}
            style={{ width: `${width}%` }}
          />
        </div>
      </div>
    </div>
  );
}
