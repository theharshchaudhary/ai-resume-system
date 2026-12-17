import { useState } from 'react';
import { Sparkles } from 'lucide-react';

// Drop a custom logo image at frontend/public/logo.png (square, transparent background
// recommended) and it's used everywhere automatically — no code changes needed. Until
// then (or if it fails to load) this falls back to the default icon mark.
const LOGO_SRC = '/logo.png';

const SIZES = {
  sm: { box: 'h-8 w-8', radius: 'rounded-lg', icon: 16 },
  md: { box: 'h-9 w-9', radius: 'rounded-xl', icon: 18 },
  lg: { box: 'h-10 w-10', radius: 'rounded-xl', icon: 20 },
  xl: { box: 'h-11 w-11', radius: 'rounded-2xl', icon: 22 },
} as const;

interface LogoProps {
  size?: keyof typeof SIZES;
  className?: string;
}

export function Logo({ size = 'md', className = '' }: LogoProps) {
  const [failed, setFailed] = useState(false);
  const s = SIZES[size];

  if (!failed) {
    return (
      <img
        src={LOGO_SRC}
        alt="ResumeAI logo"
        onError={() => setFailed(true)}
        className={`${s.box} ${s.radius} object-cover shrink-0 ${className}`}
      />
    );
  }

  return (
    <div className={`${s.box} ${s.radius} bg-sky-600 flex items-center justify-center shadow-md shadow-sky-600/20 shrink-0 ${className}`}>
      <Sparkles size={s.icon} className="text-white" />
    </div>
  );
}
