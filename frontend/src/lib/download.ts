/** Save a Blob as a file in the browser. */
export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** "Aarav Shrestha" -> "aarav-shrestha" for file names. */
export function slug(text: string, fallback = 'resume') {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || fallback;
}

const JD_KEY = 'resumeai.last_jd';

/** The last job description typed in any tab, so it doesn't need pasting twice. */
export function lastJd() {
  try {
    return sessionStorage.getItem(JD_KEY) || '';
  } catch {
    return '';
  }
}

export function rememberJd(text: string) {
  try {
    sessionStorage.setItem(JD_KEY, text);
  } catch {
    /* private mode */
  }
}
