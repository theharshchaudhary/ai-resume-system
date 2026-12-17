import { describe, expect, it } from 'vitest';
import { JOB_SITES, searchTerm } from './jobSites';

describe('job site links', () => {
  it('turns a posting title into a search term', () => {
    expect(searchTerm('Junior Backend Developer (Python) - Remote')).toBe('Backend Developer');
    expect(searchTerm('Senior Data Analyst')).toBe('Data Analyst');
    expect(searchTerm('Intern')).toBe('Intern');
  });

  it('builds encoded search URLs', () => {
    const urls = JOB_SITES.map((s) => s.url('C# & .NET'));
    expect(urls[0]).toBe('https://merojob.com/search/?q=C%23%20%26%20.NET');
    expect(urls.every((u) => u.startsWith('https://'))).toBe(true);
  });
});
