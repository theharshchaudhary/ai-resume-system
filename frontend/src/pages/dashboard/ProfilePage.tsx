import { useEffect, useRef, useState } from 'react';
import { User as UserIcon, MapPin, Briefcase, Linkedin, Github, Camera, Save, AtSign } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { api, ApiError, resolveAssetUrl } from '@/lib/api';
import { Card, CardBody, CardHeader } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input, Textarea } from '@/components/ui/Input';
import { Skeleton, SkeletonText } from '@/components/ui/Skeleton';
import type { UserProfile } from '@/types';

export function ProfilePage() {
  const { refreshProfile, updateProfileName } = useAuth();
  const { toast } = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingPic, setUploadingPic] = useState(false);
  const [form, setForm] = useState<UserProfile>({ full_name: '' });
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      try {
        const p = await api.getProfile();
        if (active) setForm(p);
      } catch (err) {
        const msg = err instanceof ApiError ? err.detail : 'Could not load profile.';
        toast(msg, 'error');
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const update = (key: keyof UserProfile, value: string) => {
    setForm((f) => ({ ...f, [key]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload: Partial<UserProfile> = {
        full_name: form.full_name,
        bio: form.bio,
        target_job: form.target_job,
        location: form.location,
        linkedin_url: form.linkedin_url,
        github_url: form.github_url,
      };
      const updated = await api.updateProfile(payload);
      setForm(updated);
      if (updated.full_name) updateProfileName(updated.full_name);
      refreshProfile();
      toast('Profile saved successfully.', 'success');
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not save profile.';
      toast(msg, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handlePicture = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      toast('Image must be under 5MB.', 'error');
      return;
    }
    setUploadingPic(true);
    try {
      const res = await api.uploadProfilePicture(file);
      setForm((f) => ({ ...f, profile_picture: res.profile_picture }));
      refreshProfile();
      toast('Profile picture updated.', 'success');
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : 'Could not upload picture.';
      toast(msg, 'error');
    } finally {
      setUploadingPic(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const initials = (form.full_name || 'U').split(' ').map((s) => s[0]).slice(0, 2).join('').toUpperCase();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile</h1>
        <p className="text-slate-500 mt-1 text-sm">Keep your profile up to date to get better analysis and recommendations.</p>
      </div>

      {loading ? (
        <Card className="p-6">
          <div className="flex items-center gap-4 mb-6">
            <Skeleton className="h-20 w-20 rounded-full" />
            <div className="flex-1"><SkeletonText lines={2} /></div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-11" />)}
          </div>
        </Card>
      ) : (
        <>
          {/* Picture card */}
          <Card>
            <CardHeader title="Profile Picture" subtitle="JPG or PNG, up to 5MB" icon={<Camera size={18} />} />
            <CardBody>
              <div className="flex items-center gap-5">
                {form.profile_picture ? (
                  <img src={resolveAssetUrl(form.profile_picture)} alt={form.full_name} className="h-20 w-20 rounded-full object-cover border-2 border-slate-200" />
                ) : (
                  <div className="h-20 w-20 rounded-full bg-sky-100 border-2 border-sky-200 flex items-center justify-center text-xl font-semibold text-sky-700">
                    {initials}
                  </div>
                )}
                <div>
                  <input ref={fileRef} type="file" accept="image/*" aria-label="Upload profile picture" className="hidden" onChange={handlePicture} />
                  <Button variant="outline" size="sm" onClick={() => fileRef.current?.click()} loading={uploadingPic} icon={<Camera size={15} />}>
                    Change Photo
                  </Button>
                  <p className="text-xs text-slate-500 mt-2">A clear headshot works best.</p>
                </div>
              </div>
            </CardBody>
          </Card>

          {/* Profile form */}
          <Card>
            <CardHeader title="Profile Details" subtitle="These details help tailor your resume analysis" icon={<UserIcon size={18} />} />
            <CardBody>
              <div className="grid sm:grid-cols-2 gap-4">
                <Input
                  label="Full Name"
                  name="full_name"
                  icon={<UserIcon size={16} />}
                  value={form.full_name || ''}
                  onChange={(e) => update('full_name', e.target.value)}
                  placeholder="Your name"
                />
                <Input
                  label="Email"
                  value={form.email || ''}
                  disabled
                  icon={<AtSign size={16} />}
                  className="opacity-60"
                />
                <Input
                  label="Target Job"
                  name="target_job"
                  icon={<Briefcase size={16} />}
                  value={form.target_job || ''}
                  onChange={(e) => update('target_job', e.target.value)}
                  placeholder="e.g. Senior Frontend Engineer"
                />
                <Input
                  label="Location"
                  name="location"
                  icon={<MapPin size={16} />}
                  value={form.location || ''}
                  onChange={(e) => update('location', e.target.value)}
                  placeholder="e.g. San Francisco, CA"
                />
                <Input
                  label="LinkedIn URL"
                  name="linkedin_url"
                  icon={<Linkedin size={16} />}
                  value={form.linkedin_url || ''}
                  onChange={(e) => update('linkedin_url', e.target.value)}
                  placeholder="https://linkedin.com/in/you"
                />
                <Input
                  label="GitHub URL"
                  name="github_url"
                  icon={<Github size={16} />}
                  value={form.github_url || ''}
                  onChange={(e) => update('github_url', e.target.value)}
                  placeholder="https://github.com/you"
                />
              </div>
              <div className="mt-4">
                <Textarea
                  label="Bio"
                  name="bio"
                  rows={4}
                  value={form.bio || ''}
                  onChange={(e) => update('bio', e.target.value)}
                  placeholder="A short summary about yourself and your career goals..."
                />
              </div>
              <div className="mt-5 flex justify-end">
                <Button onClick={handleSave} loading={saving} icon={saving ? undefined : <Save size={16} />}>
                  {saving ? 'Saving...' : 'Save Changes'}
                </Button>
              </div>
            </CardBody>
          </Card>
        </>
      )}
    </div>
  );
}
