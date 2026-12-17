import {
  Mail, Phone, Linkedin, Github, Globe, GraduationCap, Briefcase, Award,
  Quote, UserCircle, FileBadge,
} from 'lucide-react';
import type { ParsedData, Profile } from '@/types';
import { Card, CardBody, CardHeader } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';

function NotProvided() {
  return <span className="text-slate-400 italic text-sm">Not provided</span>;
}

function LinkIcon({ href, icon, label }: { href: string; icon: React.ReactNode; label: string }) {
  if (!href) return null;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="h-9 w-9 rounded-lg bg-slate-100 hover:bg-sky-50 border border-slate-200 hover:border-sky-300 text-slate-500 hover:text-sky-600 flex items-center justify-center transition-all"
      title={label}
    >
      {icon}
    </a>
  );
}

export function SummaryTab({ parsed, profile }: { parsed: ParsedData; profile: Profile }) {
  const pi = parsed.personal_info;
  return (
    <div className="space-y-6">
      {/* Candidate info card */}
      <Card>
        <CardBody>
          <div className="flex flex-col sm:flex-row sm:items-center gap-4">
            <div className="h-16 w-16 rounded-2xl bg-sky-50 border border-sky-200 flex items-center justify-center shrink-0">
              <UserCircle size={32} className="text-sky-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h2 className="text-xl font-bold text-slate-900 truncate">{pi.name || 'Candidate'}</h2>
              <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-500">
                {pi.email ? (
                  <a href={`mailto:${pi.email}`} className="inline-flex items-center gap-1.5 hover:text-sky-600 transition-colors">
                    <Mail size={14} /> <span className="truncate max-w-[220px]">{pi.email}</span>
                  </a>
                ) : <span className="inline-flex items-center gap-1.5"><Mail size={14} /> <NotProvided /></span>}
                {pi.phone ? (
                  <span className="inline-flex items-center gap-1.5"><Phone size={14} /> {pi.phone}</span>
                ) : <span className="inline-flex items-center gap-1.5"><Phone size={14} /> <NotProvided /></span>}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <LinkIcon href={pi.linkedin} icon={<Linkedin size={16} />} label="LinkedIn" />
              <LinkIcon href={pi.github} icon={<Github size={16} />} label="GitHub" />
              <LinkIcon href={pi.portfolio} icon={<Globe size={16} />} label="Portfolio" />
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Narrative */}
      {profile.narrative && (
        <Card>
          <CardBody>
            <div className="relative pl-6 border-l-2 border-sky-300">
              <Quote size={18} className="text-sky-400 absolute -left-2.5 top-0 bg-white p-0.5 rounded" />
              <p className="text-slate-700 leading-relaxed text-[15px]">{profile.narrative}</p>
            </div>
          </CardBody>
        </Card>
      )}

      {/* Skills */}
      <Card>
        <CardHeader title="Skills" icon={<FileBadge size={18} />} subtitle={`${parsed.skills.length} skill${parsed.skills.length === 1 ? '' : 's'}`} />
        <CardBody>
          {parsed.skills.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {parsed.skills.map((s, i) => (
                <Badge key={i} color="blue">{s}</Badge>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No skills listed.</p>
          )}
        </CardBody>
      </Card>

      {/* Education + Experience grid */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader title="Education" icon={<GraduationCap size={18} />} />
          <CardBody className="space-y-4">
            {parsed.education.length > 0 ? parsed.education.map((e, i) => (
              <div key={i} className="border-l-2 border-slate-200 pl-4">
                <p className="font-semibold text-slate-900">{e.degree}</p>
                <p className="text-sm text-slate-500 mt-0.5">{e.institution}</p>
                <div className="flex items-center gap-3 mt-1 text-xs text-slate-400">
                  {e.year && <span>{e.year}</span>}
                  {e.gpa && <span>GPA: {e.gpa}</span>}
                </div>
              </div>
            )) : <p className="text-sm text-slate-500">No education listed.</p>}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Experience" icon={<Briefcase size={18} />} />
          <CardBody className="space-y-4">
            {parsed.experience.length > 0 ? parsed.experience.map((x, i) => (
              <div key={i} className="border-l-2 border-slate-200 pl-4">
                <p className="font-semibold text-slate-900">{x.title}</p>
                <p className="text-sm text-slate-500 mt-0.5">{x.company}{x.duration ? ` · ${x.duration}` : ''}</p>
                {x.description && <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{x.description}</p>}
              </div>
            )) : <p className="text-sm text-slate-500">No experience listed.</p>}
          </CardBody>
        </Card>
      </div>

      {/* Certifications */}
      {parsed.certifications.length > 0 && (
        <Card>
          <CardHeader title="Certifications" icon={<Award size={18} />} />
          <CardBody>
            <ul className="space-y-2.5">
              {parsed.certifications.map((c, i) => (
                <li key={i} className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-slate-800">{c.name}</span>
                  <span className="text-slate-400 text-xs shrink-0">{c.issuer}{c.year ? ` · ${c.year}` : ''}</span>
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      )}

      {/* Projects (if any) */}
      {parsed.projects.length > 0 && (
        <Card>
          <CardHeader title="Projects" icon={<Briefcase size={18} />} />
          <CardBody className="space-y-4">
            {parsed.projects.map((p, i) => (
              <div key={i} className="border-l-2 border-slate-200 pl-4">
                <p className="font-semibold text-slate-900">{p.name}</p>
                {p.description && <p className="text-sm text-slate-500 mt-1">{p.description}</p>}
                {p.technologies.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {p.technologies.map((t, j) => <Badge key={j} color="slate">{t}</Badge>)}
                  </div>
                )}
              </div>
            ))}
          </CardBody>
        </Card>
      )}
    </div>
  );
}
