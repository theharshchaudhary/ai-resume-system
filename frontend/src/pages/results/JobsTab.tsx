import { useEffect, useState } from 'react';
import { Building2, MapPin, Briefcase, Sparkles, ExternalLink } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useToast } from '@/context/ToastContext';
import { Card, CardBody } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Skeleton, SkeletonText } from '@/components/ui/Skeleton';
import { compatBand, SCORE_COLORS } from '@/lib/scores';
import { JOB_SITES, searchTerm } from '@/lib/jobSites';
import type { JobRecommendation, Recommend } from '@/types';

interface JobsTabProps {
  resultId: number;
}

export function JobsTab({ resultId }: JobsTabProps) {
  const [loading, setLoading] = useState(true);
  const [jobs, setJobs] = useState<JobRecommendation[]>([]);
  const { toast } = useToast();

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      try {
        const data: Recommend = await api.recommend(resultId);
        if (active) setJobs(data.recommendations || []);
      } catch (err) {
        if (!active) return;
        const msg = err instanceof ApiError ? err.detail : 'Could not load job recommendations. Make sure the backend is running.';
        toast(msg, 'error');
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resultId]);

  if (loading) {
    return (
      <div className="space-y-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <Card key={i} className="p-5">
            <div className="flex items-start gap-4">
              <Skeleton className="h-12 w-12 rounded-xl shrink-0" />
              <div className="flex-1">
                <Skeleton className="h-5 w-1/3 mb-2" />
                <SkeletonText lines={3} />
              </div>
            </div>
          </Card>
        ))}
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <Card className="p-12 text-center">
        <div className="flex flex-col items-center">
          <div className="h-14 w-14 rounded-2xl bg-slate-100 flex items-center justify-center mb-3">
            <Briefcase size={24} className="text-slate-400" />
          </div>
          <p className="text-slate-700 font-medium">No job matches yet</p>
          <p className="text-slate-500 text-sm mt-1">Recommendations will appear here once available.</p>
        </div>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-sm text-slate-500">
        <Sparkles size={16} className="text-sky-500" />
        <span>{jobs.length} job match{jobs.length === 1 ? '' : 'es'} based on your profile</span>
      </div>
      {jobs.slice(0, 5).map((job) => {
        const band = compatBand(job.compatibility_percent);
        const colors = SCORE_COLORS[band];
        return (
          <Card key={job.job_id} hover className="animate-fade-in">
            <CardBody>
              <div className="flex flex-col sm:flex-row sm:items-start gap-4">
                <div className="h-12 w-12 rounded-xl bg-slate-100 flex items-center justify-center shrink-0">
                  <Building2 size={22} className="text-slate-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h3 className="font-semibold text-slate-900 text-lg leading-tight">{job.title}</h3>
                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5 text-sm text-slate-500">
                        <span className="inline-flex items-center gap-1.5"><Building2 size={14} /> {job.company}</span>
                        {job.location && <span className="inline-flex items-center gap-1.5"><MapPin size={14} /> {job.location}</span>}
                      </div>
                    </div>
                    <div className="flex flex-col items-end gap-1.5 shrink-0">
                      <span className={`inline-flex items-center rounded-full px-3 py-1 text-sm font-semibold ${colors.bg} ${colors.text} ${colors.border} border`}>
                        {Math.round(job.compatibility_percent)}% match
                      </span>
                    </div>
                  </div>
                  {job.explanation && (
                    <p className="text-sm text-slate-500 mt-3 leading-relaxed">{job.explanation}</p>
                  )}
                  {(job.domain || (job.matched_skills && job.matched_skills.length > 0)) && (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {job.domain && <Badge color="blue">{job.domain}</Badge>}
                      {job.matched_skills?.map((skill) => (
                        <Badge key={skill} color="slate">{skill}</Badge>
                      ))}
                    </div>
                  )}
                  <div className="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center gap-2 text-xs">
                    <span className="text-slate-500">Find real “{searchTerm(job.title)}” openings:</span>
                    {JOB_SITES.map((site) => (
                      <a
                        key={site.name}
                        href={site.url(searchTerm(job.title))}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-full border border-slate-200 px-2.5 py-1 font-medium text-sky-700 hover:border-sky-300 hover:bg-sky-50"
                      >
                        {site.name} <ExternalLink size={11} aria-hidden="true" />
                      </a>
                    ))}
                  </div>
                </div>
              </div>
            </CardBody>
          </Card>
        );
      })}
    </div>
  );
}
