/** Job sites a job title can be searched on. Search URLs checked Dec 2026. */
export const JOB_SITES = [
  { name: 'Merojob', url: (q: string) => `https://merojob.com/search/?q=${encodeURIComponent(q)}` },
  { name: 'JobsNepal', url: (q: string) => `https://www.jobsnepal.com/search?q=${encodeURIComponent(q)}` },
  { name: 'Kumarijob', url: (q: string) => `https://www.kumarijob.com/search?keywords=${encodeURIComponent(q)}` },
  { name: 'LinkedIn', url: (q: string) => `https://www.linkedin.com/jobs/search/?keywords=${encodeURIComponent(q)}&location=Nepal` },
];

/** "Junior Backend Developer (Python) - Remote" -> "Backend Developer": what people type into a job site. */
export function searchTerm(title: string) {
  return title
    .replace(/\(.*?\)/g, ' ')
    .split(/\s[-–—|]\s/)[0]
    .replace(/\b(junior|senior|sr\.?|jr\.?|intern(ship)?|trainee|lead|mid-level)\b/gi, ' ')
    .replace(/\s+/g, ' ')
    .trim() || title.trim();
}
