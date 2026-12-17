import { useEffect, useState } from 'react';
import { siteApi, type SiteSettings, type TeamMemberInfo } from '@/lib/api';

export type TeamMember = TeamMemberInfo;

// Shown until the backend answers, and if it can't be reached. The real list is
// edited on the /setup page ("Your team") and saved in backend/data/site.json.
export const DEFAULT_SITE: SiteSettings = {
  show_team: true,
  team_title: 'Built by',
  team_subtitle:
    'A final-year capstone team at Nepal College of Information Technology (NCIT), affiliated with Pokhara University.',
  team: [
    { name: 'Harsh Chaudhary', role: 'AI Engineer & Backend Developer', photo: '/team/harsh.jpg', url: '' },
    { name: 'Kaushal Sah', role: 'Backend Developer', photo: '/team/kaushal.jpg', url: '' },
    { name: 'Pranil Poudel', role: 'Frontend Developer', photo: '/team/pranil.jpg', url: '' },
    { name: 'Khushnuda Ansari', role: 'Documentation & QA', photo: '/team/khusnuda.jpeg', url: '' },
  ],
};

let cached: SiteSettings | null = null;
let inflight: Promise<SiteSettings> | null = null;
const listeners = new Set<(s: SiteSettings) => void>();

function load(): Promise<SiteSettings> {
  if (!inflight) {
    inflight = siteApi.get().catch(() => DEFAULT_SITE).then((s) => {
      cached = s;
      return s;
    });
  }
  return inflight;
}

/** Call after saving on /setup so every mounted section updates at once. */
export function publishSite(s: SiteSettings) {
  cached = s;
  inflight = Promise.resolve(s);
  listeners.forEach((fn) => fn(s));
}

/** Landing-page settings (team ring, footer credits), fetched once per page load. */
export function useSiteSettings(): SiteSettings {
  const [site, setSite] = useState<SiteSettings>(cached ?? DEFAULT_SITE);
  useEffect(() => {
    let alive = true;
    listeners.add(setSite);
    load().then((s) => alive && setSite(s));
    return () => {
      alive = false;
      listeners.delete(setSite);
    };
  }, []);
  return site;
}
