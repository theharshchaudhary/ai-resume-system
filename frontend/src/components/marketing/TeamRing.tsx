import { useEffect, useState } from 'react';
import { useAutoCycle } from '@/lib/useAutoCycle';
import { teamPhotoUrl } from '@/lib/api';
import type { TeamMember } from '@/data/team';

const AVATAR = 76; // px — fixed so the circular-placement math stays correct at every viewport width

// More people need a wider circle so the avatars don't overlap.
function radiusFor(count: number) {
  if (count <= 4) return 104;
  if (count <= 6) return 124;
  return 144;
}

function initials(name: string) {
  return name.split(' ').filter(Boolean).map((s) => s[0]).slice(0, 2).join('').toUpperCase();
}

function Avatar({ member, active }: { member: TeamMember; active: boolean }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [member.photo]);
  return (
    <div
      className={`h-full w-full rounded-full overflow-hidden transition-all duration-300 ${
        active ? 'ring-4 ring-sky-400 shadow-xl shadow-sky-500/30 scale-110' : 'ring-2 ring-slate-200 opacity-60'
      }`}
    >
      {member.photo && !failed ? (
        <img
          src={teamPhotoUrl(member.photo)}
          alt={member.name}
          onError={() => setFailed(true)}
          className="h-full w-full object-cover"
        />
      ) : (
        <div className="h-full w-full bg-sky-100 flex items-center justify-center text-sky-700 font-semibold">
          {initials(member.name)}
        </div>
      )}
    </div>
  );
}

export function TeamRing({ members }: { members: TeamMember[] }) {
  const count = members.length;
  const [activeIndex, setActiveIndex] = useAutoCycle(count, 3000);
  // The list can shrink after an edit on /setup; never point past its end.
  const current = count ? activeIndex % count : 0;
  const active = members[current];
  if (!active) return null;

  const radius = count === 1 ? 0 : radiusFor(count);
  const step = 360 / count;
  const size = radius * 2 + AVATAR;

  return (
    <div className="flex flex-col items-center">
      <div className="relative mx-auto" style={{ width: size, height: size }}>
        {count > 1 && (
          <div
            className="absolute top-1/2 left-1/2 rounded-full border border-dashed border-sky-200 -translate-x-1/2 -translate-y-1/2"
            style={{ width: radius * 2, height: radius * 2 }}
          />
        )}
        {members.map((member, i) => {
          const angle = -90 - i * step + current * step;
          return (
            <button
              key={`${i}-${member.name}`}
              onClick={() => setActiveIndex(i)}
              aria-label={`Show details for ${member.name}`}
              aria-pressed={i === current}
              className="absolute top-1/2 left-1/2 transition-transform duration-700 ease-in-out focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/60 rounded-full"
              style={{
                width: AVATAR,
                height: AVATAR,
                marginTop: -AVATAR / 2,
                marginLeft: -AVATAR / 2,
                transform: `rotate(${angle}deg) translate(${radius}px) rotate(${-angle}deg)`,
              }}
            >
              <Avatar member={member} active={i === current} />
            </button>
          );
        })}
      </div>

      <div key={current} className="mt-6 text-center animate-fade-in">
        {active.url ? (
          <a
            href={active.url}
            target="_blank"
            rel="noopener noreferrer"
            className="font-semibold text-slate-900 text-lg hover:text-sky-600 transition-colors"
          >
            {active.name}
          </a>
        ) : (
          <p className="font-semibold text-slate-900 text-lg">{active.name}</p>
        )}
        {active.role && <p className="text-sm text-sky-600 font-medium mt-0.5">{active.role}</p>}
      </div>

      {count > 1 && (
        <div className="flex items-center gap-1.5 mt-4">
          {members.map((m, i) => (
            <button
              key={`${i}-${m.name}`}
              onClick={() => setActiveIndex(i)}
              aria-label={`Jump to ${m.name}`}
              className={`h-1.5 rounded-full transition-all ${i === current ? 'w-6 bg-sky-600' : 'w-1.5 bg-slate-300'}`}
            />
          ))}
        </div>
      )}
    </div>
  );
}
