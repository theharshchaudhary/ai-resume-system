import { useEffect, useRef, useState } from 'react';
import { ArrowDown, ArrowUp, Camera, Eye, EyeOff, Plus, Save, Trash2, Users } from 'lucide-react';
import { ApiError, siteApi, teamPhotoUrl, type SiteSettings, type TeamMemberInfo } from '@/lib/api';
import { DEFAULT_SITE, publishSite } from '@/data/team';
import { useToast } from '@/context/ToastContext';
import { Button } from '@/components/ui/Button';
import { Card, CardBody, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { TeamRing } from '@/components/marketing/TeamRing';

const MAX_MEMBERS = 8;
const MAX_PHOTO_MB = 2;

function errorText(err: unknown) {
  return err instanceof ApiError ? err.detail : 'Could not reach the backend.';
}

function PhotoButton({ member, onUploaded }: { member: TeamMemberInfo; onUploaded: (photo: string) => void }) {
  const { toast } = useToast();
  const input = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [broken, setBroken] = useState(false);
  useEffect(() => setBroken(false), [member.photo]);

  const pick = async (file?: File) => {
    if (!file) return;
    if (file.size > MAX_PHOTO_MB * 1024 * 1024) {
      toast(`Pick a photo under ${MAX_PHOTO_MB} MB`, 'error');
      return;
    }
    setUploading(true);
    try {
      const { photo } = await siteApi.uploadPhoto(file);
      onUploaded(photo);
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setUploading(false);
      if (input.current) input.current.value = '';
    }
  };

  const initials = member.name.split(' ').filter(Boolean).map((s) => s[0]).slice(0, 2).join('').toUpperCase();

  return (
    <button
      type="button"
      onClick={() => input.current?.click()}
      title="Upload a photo (JPG, PNG or WebP, square looks best)"
      className="relative h-14 w-14 shrink-0 rounded-full overflow-hidden ring-2 ring-slate-200 hover:ring-sky-400 transition-all group"
    >
      {member.photo && !broken ? (
        <img src={teamPhotoUrl(member.photo)} alt="" onError={() => setBroken(true)} className="h-full w-full object-cover" />
      ) : (
        <span className="h-full w-full bg-sky-100 flex items-center justify-center text-sky-700 font-semibold text-sm">
          {initials || '?'}
        </span>
      )}
      <span className={`absolute inset-0 flex items-center justify-center bg-slate-900/50 text-white transition-opacity ${uploading ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`}>
        <Camera size={18} className={uploading ? 'animate-pulse' : ''} />
      </span>
      <input
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        className="hidden"
        onChange={(e) => pick(e.target.files?.[0])}
      />
    </button>
  );
}

/** Setup step: who appears in the "Built by" ring on the landing page. */
export function TeamEditor({ step }: { step: number }) {
  const { toast } = useToast();
  const [site, setSite] = useState<SiteSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    siteApi.get().then(setSite).catch(() => setSite(DEFAULT_SITE));
  }, []);

  if (!site) return null;

  const change = (next: Partial<SiteSettings>) => {
    setSite({ ...site, ...next });
    setDirty(true);
  };
  const setMember = (i: number, patch: Partial<TeamMemberInfo>) =>
    change({ team: site.team.map((m, j) => (j === i ? { ...m, ...patch } : m)) });
  const move = (i: number, by: number) => {
    const team = [...site.team];
    const [m] = team.splice(i, 1);
    team.splice(i + by, 0, m);
    change({ team });
  };

  const save = async () => {
    if (site.team.some((m) => !m.name.trim())) {
      toast('Every member needs a name (or remove the empty row)', 'error');
      return;
    }
    setSaving(true);
    try {
      const saved = await siteApi.saveTeam(site);
      setSite(saved);
      publishSite(saved);
      setDirty(false);
      toast('Team saved. It shows on the home page now.', 'success');
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setSaving(false);
    }
  };

  const preview = site.team.filter((m) => m.name.trim());

  return (
    <Card>
      <CardHeader
        title={`${step}. Your team (optional)`}
        subtitle="The “Built by” ring on the home page. Put your own names here when you present the project."
        icon={<Users size={20} />}
      />
      <CardBody className="space-y-5">
        <label className="flex items-center gap-3 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={site.show_team}
            onChange={(e) => change({ show_team: e.target.checked })}
            className="h-4 w-4 accent-sky-600"
          />
          <span className="text-sm text-slate-700 flex items-center gap-1.5">
            {site.show_team ? <Eye size={16} /> : <EyeOff size={16} />}
            Show the team section on the home page
          </span>
        </label>

        {site.show_team && (
          <>
            <div className="grid sm:grid-cols-3 gap-3">
              <Input label="Heading" value={site.team_title} maxLength={80} onChange={(e) => change({ team_title: e.target.value })} />
              <div className="sm:col-span-2">
                <Input
                  label="Line under the heading"
                  value={site.team_subtitle}
                  maxLength={300}
                  placeholder="e.g. Final-year project, Your College, 2026"
                  onChange={(e) => change({ team_subtitle: e.target.value })}
                />
              </div>
            </div>

            <div className="space-y-3">
              {site.team.map((m, i) => (
                <div key={i} className="flex flex-wrap sm:flex-nowrap items-center gap-3 rounded-xl border border-slate-200 p-3">
                  <PhotoButton member={m} onUploaded={(photo) => setMember(i, { photo })} />
                  <div className="grid sm:grid-cols-3 gap-2 flex-1 min-w-0">
                    <Input aria-label="Name" placeholder="Name" value={m.name} maxLength={60} onChange={(e) => setMember(i, { name: e.target.value })} />
                    <Input aria-label="Role" placeholder="Role, e.g. Frontend" value={m.role} maxLength={80} onChange={(e) => setMember(i, { role: e.target.value })} />
                    <Input aria-label="Link" placeholder="Link (optional) https://…" value={m.url} maxLength={300} onChange={(e) => setMember(i, { url: e.target.value })} />
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <button type="button" aria-label="Move up" disabled={i === 0} onClick={() => move(i, -1)} className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 disabled:opacity-30">
                      <ArrowUp size={16} />
                    </button>
                    <button type="button" aria-label="Move down" disabled={i === site.team.length - 1} onClick={() => move(i, 1)} className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 disabled:opacity-30">
                      <ArrowDown size={16} />
                    </button>
                    <button type="button" aria-label="Remove" onClick={() => change({ team: site.team.filter((_, j) => j !== i) })} className="p-1.5 rounded-lg text-red-500 hover:bg-red-50">
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                icon={<Plus size={14} />}
                disabled={site.team.length >= MAX_MEMBERS}
                onClick={() => change({ team: [...site.team, { name: '', role: '', photo: '', url: '' }] })}
              >
                Add member
              </Button>
              <span className="text-xs text-slate-500">
                Up to {MAX_MEMBERS} people. Click a circle to upload a photo (under {MAX_PHOTO_MB} MB); no photo shows initials.
              </span>
            </div>

            {preview.length > 0 && (
              <div className="rounded-xl bg-slate-50 border border-slate-200 py-8">
                <p className="text-center text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Preview</p>
                <p className="text-center text-xl font-bold text-slate-900">{site.team_title || 'Built by'}</p>
                {site.team_subtitle && <p className="text-center text-sm text-slate-500 mt-1 mb-6 px-4">{site.team_subtitle}</p>}
                <TeamRing members={preview} />
              </div>
            )}
          </>
        )}

        <div className="flex items-center gap-3">
          <Button onClick={save} loading={saving} disabled={!dirty} icon={<Save size={16} />}>
            Save team
          </Button>
          {dirty && <span className="text-sm text-amber-600">Unsaved changes</span>}
        </div>
      </CardBody>
    </Card>
  );
}
