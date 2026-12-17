import { useCallback, useEffect, useState, type ReactNode } from 'react';
import {
  AlertTriangle, ArrowRight, CheckCircle2, Cloud, Cpu, Database, Download, ExternalLink,
  KeyRound, Loader2, Play, RefreshCw, ShieldCheck, XCircle,
} from 'lucide-react';
import { ApiError, setupApi, type SetupProvider, type SetupStatus } from '@/lib/api';
import { useRouter } from '@/context/RouterContext';
import { useToast } from '@/context/ToastContext';
import { Button } from '@/components/ui/Button';
import { Card, CardBody, CardHeader } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Logo } from '@/components/ui/Logo';
import { TeamEditor } from '@/components/setup/TeamEditor';

type Mode = 'local' | 'cloud';

function errorText(err: unknown) {
  return err instanceof ApiError ? err.detail : 'Could not reach the backend. Is START.bat still running?';
}

function CheckRow({ ok, label, detail, action }: { ok: boolean | null; label: string; detail?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3 py-3 border-b border-slate-100 last:border-0">
      <div className="flex items-start gap-3">
        {ok === null ? (
          <AlertTriangle size={20} className="text-amber-500 mt-0.5 shrink-0" />
        ) : ok ? (
          <CheckCircle2 size={20} className="text-emerald-500 mt-0.5 shrink-0" />
        ) : (
          <XCircle size={20} className="text-red-500 mt-0.5 shrink-0" />
        )}
        <div>
          <p className="font-medium text-slate-900">{label}</p>
          {detail && <p className="text-sm text-slate-500">{detail}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

export function SetupPage() {
  const { navigate } = useRouter();
  const { toast } = useToast();
  const [status, setStatus] = useState<SetupStatus | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>('local');
  const [providerId, setProviderId] = useState('groq');
  const [model, setModel] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const [pull, setPull] = useState<{ percent: number | null; status: string } | null>(null);
  const [test, setTest] = useState<{ ok: boolean; message: string; seconds: number } | null>(null);
  const [showMySQL, setShowMySQL] = useState(false);
  const [mysql, setMysql] = useState({ host: 'localhost', port: 3306, user: 'root', password: '', database: 'ai_resume_db' });

  const load = useCallback(async (initial = false) => {
    try {
      const s = await setupApi.status();
      setStatus(s);
      setLoadError(null);
      if (initial) {
        setMode(s.ai.local ? 'local' : 'cloud');
        if (!s.ai.local) {
          setProviderId(s.ai.provider);
          setModel(s.ai.model);
          setBaseUrl(s.ai.base_url || '');
        }
      }
    } catch (err) {
      setLoadError(errorText(err));
    }
  }, []);

  useEffect(() => {
    load(true);
  }, [load]);

  const provider: SetupProvider | undefined = status?.providers.find((p) => p.id === providerId);
  const cloudProviders = status?.providers.filter((p) => p.kind !== 'ollama') ?? [];

  const run = async (name: string, fn: () => Promise<void>) => {
    setBusy(name);
    try {
      await fn();
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      setBusy(null);
    }
  };

  const startOllama = () =>
    run('start', async () => {
      await setupApi.startOllama();
      // Give the service a few seconds to come up, then re-check.
      for (let i = 0; i < 10; i++) {
        await new Promise((r) => setTimeout(r, 1000));
        const s = await setupApi.status();
        setStatus(s);
        if (s.ollama.running) return;
      }
      toast('Ollama did not start. Try opening the Ollama app from the Start menu.', 'error');
    });

  const downloadModel = () =>
    run('pull', async () => {
      setPull({ percent: null, status: 'Starting download…' });
      await setupApi.pullModel((percent, s) => setPull({ percent, status: s }));
      setPull(null);
      toast('Model downloaded', 'success');
      await load();
    });

  const saveAndTest = () =>
    run('test', async () => {
      setTest(null);
      if (mode === 'local') {
        await setupApi.saveAI({ provider: 'ollama', model: '', api_key: '', base_url: '' });
      } else {
        if (!provider) return;
        if (provider.needs_key && !apiKey && !(status?.ai.has_key && status.ai.provider === providerId)) {
          toast('Paste your API key first', 'error');
          return;
        }
        await setupApi.saveAI({ provider: providerId, model, api_key: apiKey, base_url: baseUrl });
        setApiKey('');
      }
      setTest(await setupApi.test());
      await load();
    });

  const saveMySQL = () =>
    run('mysql', async () => {
      await setupApi.useMySQL(mysql);
      toast('MySQL saved. Close the START window and run START.bat again to switch.', 'success');
    });

  const finish = () =>
    run('finish', async () => {
      await setupApi.finish();
      toast('Setup complete!', 'success');
      navigate({ name: 'home' });
    });

  if (loadError) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 bg-slate-50">
        <Card className="max-w-md w-full">
          <CardBody className="text-center space-y-4">
            <XCircle size={40} className="text-red-500 mx-auto" />
            <p className="text-slate-700">{loadError}</p>
            <Button onClick={() => load(true)} icon={<RefreshCw size={16} />}>Try again</Button>
          </CardBody>
        </Card>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <Loader2 size={32} className="animate-spin-slow text-sky-600" />
      </div>
    );
  }

  const o = status.ollama;
  const localReady = o.running && o.has_model;
  const systemOk = status.python_ok && status.database.ok && status.storage_ok;
  const aiReady = test?.ok ?? false;

  return (
    <div className="min-h-screen bg-slate-50 py-10 px-4">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center gap-3">
          <Logo size="lg" />
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Setup</h1>
            <p className="text-slate-500 text-sm">A few quick steps. You can change these later at <code>#/setup</code>.</p>
          </div>
        </div>

        {/* Step 1: system */}
        <Card>
          <CardHeader title="1. System check" subtitle="Everything the app needs on this computer" icon={<ShieldCheck size={20} />} />
          <CardBody className="py-1">
            <CheckRow ok={status.python_ok} label={`Python ${status.python}`} detail={status.python_ok ? undefined : 'Python 3.10 or newer is needed.'} />
            <CheckRow
              ok={status.database.ok}
              label={`Database: ${status.database.kind}`}
              detail={status.database.ok ? undefined : `Can't connect (${status.database.error}).`}
              action={
                <button className="text-sm text-sky-600 hover:underline" onClick={() => setShowMySQL((v) => !v)}>
                  {showMySQL ? 'Hide' : 'Use MySQL instead'}
                </button>
              }
            />
            {showMySQL && (
              <div className="grid sm:grid-cols-2 gap-3 py-4 border-b border-slate-100">
                <Input label="Host" value={mysql.host} onChange={(e) => setMysql({ ...mysql, host: e.target.value })} />
                <Input label="Port" type="number" value={mysql.port} onChange={(e) => setMysql({ ...mysql, port: Number(e.target.value) })} />
                <Input label="User" value={mysql.user} onChange={(e) => setMysql({ ...mysql, user: e.target.value })} />
                <Input label="Password" type="password" value={mysql.password} onChange={(e) => setMysql({ ...mysql, password: e.target.value })} />
                <Input label="Database name" value={mysql.database} onChange={(e) => setMysql({ ...mysql, database: e.target.value })} />
                <div className="flex items-end">
                  <Button variant="outline" onClick={saveMySQL} loading={busy === 'mysql'} icon={<Database size={16} />} fullWidth>
                    Test and save
                  </Button>
                </div>
                <p className="sm:col-span-2 text-xs text-slate-500">
                  Optional. SQLite already works with no setup. With XAMPP, start MySQL first; the database is created for you.
                </p>
              </div>
            )}
            <CheckRow ok={status.storage_ok} label="Upload folder is writable" />
          </CardBody>
        </Card>

        {/* Step 2: AI */}
        <Card>
          <CardHeader title="2. Choose the AI" subtitle="The four agents use it to read, critique and match resumes" icon={<Cpu size={20} />} />
          <CardBody className="space-y-5">
            <div className="grid sm:grid-cols-2 gap-3">
              {([
                ['local', <Cpu key="i" size={22} />, 'Local AI (Ollama)', 'Private and free. Resumes never leave this computer. Needs about 8 GB RAM.'],
                ['cloud', <Cloud key="i" size={22} />, 'Cloud API', 'For laptops that can’t run a local model. Uses an API key.'],
              ] as const).map(([id, icon, title, text]) => (
                <button
                  key={id}
                  onClick={() => { setMode(id); setTest(null); }}
                  className={`text-left p-4 rounded-xl border-2 transition-all ${mode === id ? 'border-sky-500 bg-sky-50' : 'border-slate-200 hover:border-slate-300 bg-white'}`}
                >
                  <div className={`mb-2 ${mode === id ? 'text-sky-600' : 'text-slate-500'}`}>{icon}</div>
                  <p className="font-semibold text-slate-900">{title}</p>
                  <p className="text-sm text-slate-500 mt-1">{text}</p>
                </button>
              ))}
            </div>

            {mode === 'local' && (
              <div className="rounded-xl border border-slate-200 px-4 py-1">
                <CheckRow
                  ok={o.installed}
                  label="Ollama installed"
                  detail={o.installed ? undefined : 'Free download for Windows, Mac and Linux.'}
                  action={!o.installed && (
                    <a href="https://ollama.com/download" target="_blank" rel="noreferrer">
                      <Button size="sm" variant="outline" icon={<ExternalLink size={14} />}>Get Ollama</Button>
                    </a>
                  )}
                />
                <CheckRow
                  ok={o.running}
                  label="Ollama running"
                  detail={o.running ? o.url : 'It runs in the background once started.'}
                  action={o.installed && !o.running && (
                    <Button size="sm" onClick={startOllama} loading={busy === 'start'} icon={<Play size={14} />}>Start</Button>
                  )}
                />
                <CheckRow
                  ok={o.has_model}
                  label="AI model llama3.2 downloaded"
                  detail={pull ? (
                    <span className="block w-64 max-w-full">
                      <span className="block h-2 rounded-full bg-slate-200 overflow-hidden mt-1">
                        <span className="block h-full bg-sky-500 transition-all" style={{ width: `${pull.percent ?? 2}%` }} />
                      </span>
                      <span className="text-xs">{pull.percent !== null ? `${pull.percent}%` : pull.status}</span>
                    </span>
                  ) : o.has_model ? undefined : 'About 2 GB, one time only.'}
                  action={o.running && !o.has_model && (
                    <Button size="sm" onClick={downloadModel} loading={busy === 'pull'} icon={<Download size={14} />}>Download</Button>
                  )}
                />
                <p className="text-xs text-slate-500 py-3">
                  No graphics card needed: on a normal laptop CPU a full analysis takes about a minute or two.
                </p>
              </div>
            )}

            {mode === 'cloud' && (
              <div className="space-y-4">
                <div className="flex gap-3 rounded-xl bg-amber-50 border border-amber-200 p-4 text-sm text-amber-900">
                  <AlertTriangle size={20} className="shrink-0 text-amber-500" />
                  <p>
                    <strong>This turns off the project’s main feature.</strong> With a cloud API, resume text is sent to
                    {' '}{provider?.label ?? 'the provider'} instead of staying on this computer, and API use may cost money.
                    Choose Local AI if your computer can run it.
                  </p>
                </div>
                <div className="grid sm:grid-cols-2 gap-2">
                  {cloudProviders.map((p) => (
                    <button
                      key={p.id}
                      onClick={() => { setProviderId(p.id); setModel(''); setTest(null); }}
                      className={`text-left px-3 py-2.5 rounded-lg border text-sm transition-all ${providerId === p.id ? 'border-sky-500 bg-sky-50 text-sky-900' : 'border-slate-200 hover:border-slate-300 text-slate-700'}`}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
                {provider && (
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div className="sm:col-span-2">
                      <Input
                        label="API key"
                        type="password"
                        icon={<KeyRound size={16} />}
                        value={apiKey}
                        onChange={(e) => setApiKey(e.target.value)}
                        placeholder={status.ai.has_key && status.ai.provider === providerId ? 'Saved. Paste a new key to replace it.' : 'Paste your key here'}
                      />
                      {provider.key_url && (
                        <a href={provider.key_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm text-sky-600 hover:underline mt-1.5">
                          Get a {provider.label.split(' (')[0]} key <ExternalLink size={12} />
                        </a>
                      )}
                    </div>
                    <Input label="Model (optional)" value={model} onChange={(e) => setModel(e.target.value)} placeholder={provider.default_model || 'model name'} />
                    {provider.needs_base_url && (
                      <Input label="API URL" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://…/v1" />
                    )}
                    <p className="sm:col-span-2 text-xs text-slate-500">The key is saved only in <code>backend/.env</code> on this computer.</p>
                  </div>
                )}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3">
              <Button
                onClick={saveAndTest}
                loading={busy === 'test'}
                disabled={mode === 'local' && !localReady}
                icon={<Play size={16} />}
              >
                Save and test
              </Button>
              {busy === 'test' && <span className="text-sm text-slate-500">Asking the AI to say OK… (the first local run can take 30 seconds)</span>}
              {test && (
                <span className={`text-sm flex items-center gap-1.5 ${test.ok ? 'text-emerald-600' : 'text-red-600'}`}>
                  {test.ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                  {test.message} {test.ok && `(${test.seconds}s)`}
                </span>
              )}
            </div>
          </CardBody>
        </Card>

        {/* Step 3: team on the landing page */}
        <TeamEditor step={3} />

        {/* Step 4: finish */}
        <Card>
          <CardHeader title="4. Finish" subtitle={aiReady ? 'All set.' : 'Test the AI first. You can also finish now and fix it later.'} icon={<CheckCircle2 size={20} />} />
          <CardBody className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-slate-600">
              {systemOk ? 'System checks passed.' : 'Some system checks failed (see step 1).'}{' '}
              AI: <strong>{status.ai.label}</strong> ({status.ai.model})
            </p>
            <Button onClick={finish} loading={busy === 'finish'} variant={aiReady ? 'primary' : 'outline'} icon={<ArrowRight size={16} />}>
              Open the app
            </Button>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
