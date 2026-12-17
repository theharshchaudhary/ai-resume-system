/** Resume files the backend accepts: PDF (text or scanned) and Word .docx. */
export const RESUME_ACCEPT =
  '.pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document';

export function isResumeFile(name: string) {
  return /\.(pdf|docx)$/i.test(name);
}

/** A user-facing reason the file can't be used, or null when it's fine. */
export function resumeFileProblem(file: File, maxSizeMB = 5): string | null {
  if (/\.doc$/i.test(file.name)) return 'Old .doc files aren’t supported. In Word use File > Save As > .docx (or PDF).';
  if (!isResumeFile(file.name)) return 'Upload a PDF or a Word (.docx) file.';
  if (file.size > maxSizeMB * 1024 * 1024) return `File is too large. Maximum size is ${maxSizeMB}MB.`;
  return null;
}
