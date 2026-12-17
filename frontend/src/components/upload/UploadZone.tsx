import { useCallback, useRef, useState, type DragEvent } from 'react';
import { UploadCloud, FileText, X, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';

interface UploadZoneProps {
  onUpload: (file: File) => void;
  loading?: boolean;
  maxSizeMB?: number;
  title?: string;
  subtitle?: string;
}

const ACCEPTED = '.pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document';

export function isResumeFile(name: string) {
  return /\.(pdf|docx)$/i.test(name);
}

export function UploadZone({ onUpload, loading = false, maxSizeMB = 5, title = 'Drop your resume here', subtitle = 'PDF or Word (.docx), up to 5MB. Scanned PDFs work too.' }: UploadZoneProps) {
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validate = (f: File): string | null => {
    if (/\.doc$/i.test(f.name)) {
      return 'Old .doc files aren\u2019t supported. In Word use File > Save As > .docx (or PDF).';
    }
    if (!isResumeFile(f.name)) {
      return 'Upload a PDF or a Word (.docx) file.';
    }
    if (f.size > maxSizeMB * 1024 * 1024) {
      return `File is too large. Maximum size is ${maxSizeMB}MB.`;
    }
    return null;
  };

  const pick = (f: File | null) => {
    if (!f) return;
    const err = validate(f);
    if (err) {
      setError(err);
      setFile(null);
      return;
    }
    setError(null);
    setFile(f);
  };

  const onDrop = useCallback((e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files?.[0];
    pick(f);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(true);
  };

  const onDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
  };

  const reset = () => {
    setFile(null);
    setError(null);
    if (inputRef.current) inputRef.current.value = '';
  };

  const handleUploadClick = () => {
    if (!file) return;
    onUpload(file);
  };

  return (
    <div className="space-y-4">
      <div
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onClick={() => !loading && inputRef.current?.click()}
        role="button"
        tabIndex={loading ? -1 : 0}
        aria-label={file ? `Selected file: ${file.name}. Press Enter to choose a different file.` : `${title}. ${subtitle}. Press Enter or Space to browse for a file.`}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !loading) {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        className={`relative cursor-pointer rounded-2xl border-2 border-dashed transition-all duration-200 px-6 py-12 text-center focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50 ${
          dragging
            ? 'border-sky-500 bg-sky-50 scale-[1.01]'
            : error
            ? 'border-red-300 bg-red-50/50'
            : file
            ? 'border-emerald-300 bg-emerald-50/50'
            : 'border-slate-300 hover:border-sky-400 bg-slate-50 hover:bg-sky-50/50'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          aria-label="Choose a resume file (PDF or Word)"
          tabIndex={-1}
          className="hidden"
          onChange={(e) => pick(e.target.files?.[0] ?? null)}
          disabled={loading}
        />

        {!file && !error && (
          <div className="flex flex-col items-center">
            <div className={`h-16 w-16 rounded-2xl flex items-center justify-center mb-4 transition-all ${dragging ? 'bg-sky-100 scale-110' : 'bg-slate-100'}`}>
              <UploadCloud size={28} className={dragging ? 'text-sky-600' : 'text-slate-400'} />
            </div>
            <p className="text-base font-medium text-slate-800">{title}</p>
            <p className="text-sm text-slate-500 mt-1">{subtitle}</p>
            <p className="text-xs text-slate-400 mt-3">or click to browse</p>
          </div>
        )}

        {file && !error && (
          <div className="flex items-center justify-center gap-3">
            <div className="h-12 w-12 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center shrink-0">
              <FileText size={22} className="text-emerald-600" />
            </div>
            <div className="text-left min-w-0">
              <p className="text-sm font-medium text-slate-900 truncate max-w-[200px] sm:max-w-xs">{file.name}</p>
              <p className="text-xs text-slate-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
            </div>
            {!loading && (
              <button
                onClick={(e) => { e.stopPropagation(); reset(); }}
                aria-label="Remove selected file"
                className="h-8 w-8 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-700 flex items-center justify-center transition-colors shrink-0"
              >
                <X size={16} />
              </button>
            )}
          </div>
        )}

        {error && (
          <div className="flex flex-col items-center">
            <div className="h-14 w-14 rounded-2xl bg-red-50 border border-red-200 flex items-center justify-center mb-3">
              <AlertCircle size={24} className="text-red-500" />
            </div>
            <p className="text-sm font-medium text-red-600">{error}</p>
            <button
              onClick={(e) => { e.stopPropagation(); reset(); inputRef.current?.click(); }}
              className="mt-3 text-sm text-sky-600 hover:text-sky-700"
            >
              Choose another file
            </button>
          </div>
        )}
      </div>

      <Button onClick={handleUploadClick} disabled={!file || loading} loading={loading} fullWidth size="lg" icon={<UploadCloud size={18} />}>
        Upload &amp; Analyse Resume
      </Button>
    </div>
  );
}
