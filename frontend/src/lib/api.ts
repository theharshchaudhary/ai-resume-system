import { AUTH_KEYS } from './storage';


// Overridable at build time via VITE_API_ORIGIN (see .env.example). In development
// (npm run dev on :5173) the API is the backend on :8000; in the built app the backend
// serves this page itself, so the API is on the same origin.
const ORIGIN_URL =
  import.meta.env.VITE_API_ORIGIN ||
  (import.meta.env.DEV ? 'http://localhost:8000' : window.location.origin);
const BASE_URL = `${ORIGIN_URL}/api/v1`;

// Backend returns uploaded file fields (e.g. profile_picture) as bare relative
// paths like "uploads/profiles/5_pic.png" — prefix with the API origin to load them.
export function resolveAssetUrl(path?: string | null): string | undefined {
  if (!path) return undefined;
  if (/^https?:\/\//.test(path)) return path;
  return `${ORIGIN_URL}/${path.replace(/^\/+/, '')}`;
}

export class ApiError extends Error {
  status: number;
  detail: string;
  constructor(message: string, status: number, detail: string) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

let isRefreshing = false;
let refreshPromise: Promise<string | null> | null = null;
let onAuthFailure: (() => void) | null = null;

export function setOnAuthFailure(cb: () => void) {
  onAuthFailure = cb;
}

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(AUTH_KEYS.authToken);
  const headers: Record<string, string> = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;
  return headers;
}

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem(AUTH_KEYS.refreshToken);
  if (!refreshToken) return null;

  try {
    const res = await fetch(`${BASE_URL}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    if (data.access_token) {
      localStorage.setItem(AUTH_KEYS.authToken, data.access_token);
      // Refresh tokens now rotate on every use — persist the new one or the
      // next refresh will be rejected as reusing an already-revoked token.
      if (data.refresh_token) {
        localStorage.setItem(AUTH_KEYS.refreshToken, data.refresh_token);
      }
      return data.access_token as string;
    }
    return null;
  } catch {
    return null;
  }
}

interface RequestOptions {
  method?: string;
  body?: BodyInit | null;
  headers?: Record<string, string>;
  isFormData?: boolean;
  skipAuth?: boolean;
  signal?: AbortSignal;
  /** Return the body as a Blob (file downloads). */
  asBlob?: boolean;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body = null, headers = {}, isFormData = false, skipAuth = false, signal, asBlob = false } = opts;
  const finalHeaders: Record<string, string> = { ...headers };
  if (!isFormData && body && !(body instanceof FormData)) {
    finalHeaders['Content-Type'] = 'application/json';
  }
  if (!skipAuth) {
    Object.assign(finalHeaders, getAuthHeaders());
  }

  let res = await fetch(`${BASE_URL}${path}`, { method, body, headers: finalHeaders, signal });
  // Handle 401 by refreshing and retrying once
  if (res.status === 401 && !skipAuth) {
    if (!isRefreshing) {
      isRefreshing = true;
      refreshPromise = refreshAccessToken();
    }
    const newToken = await refreshPromise;
    isRefreshing = false;
    refreshPromise = null;
    if (newToken) {
      Object.assign(finalHeaders, { Authorization: `Bearer ${newToken}` });
      res = await fetch(`${BASE_URL}${path}`, { method, body, headers: finalHeaders, signal });
    } else {
      if (onAuthFailure) onAuthFailure();
      throw new ApiError('Session expired', 401, 'Your session has expired. Please log in again.');
    }
  }

  if (!res.ok) {
    let detail = 'Something went wrong';
    try {
      const errData = await res.json();
      detail = errData.detail || errData.message || detail;
    } catch {
      // non-json error
      try {
        const text = await res.text();
        if (text) detail = text;
      } catch {
        // ignore
      }
    }
    if (res.status === 429) {
      detail = 'Too many requests, please wait a moment.';
    }
    throw new ApiError(detail, res.status, detail);
  }

  // Handle 204 No Content
  if (res.status === 204) return {} as T;
  if (asBlob) return (await res.blob()) as unknown as T;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return (await res.json()) as T;
  }
  return (await res.text()) as unknown as T;
}

export interface SetupProvider {
  id: string;
  label: string;
  kind: 'ollama' | 'openai' | 'anthropic';
  default_model: string;
  key_url?: string | null;
  needs_key: boolean;
  needs_base_url: boolean;
}

export interface SetupStatus {
  setup_done: boolean;
  python: string;
  python_ok: boolean;
  database: { ok: boolean; kind: string; error?: string };
  storage_ok: boolean;
  ollama: { installed: boolean; running: boolean; models: string[]; has_model: boolean; url: string };
  ai: { provider: string; label: string; model: string; local: boolean; has_key: boolean; base_url: string };
  providers: SetupProvider[];
}

export interface SetupState {
  setup_done: boolean;
  demo_mode: boolean;
  ai: { provider: string; label: string; model: string; local: boolean };
}

export const setupApi = {
  state() {
    return request<SetupState>('/setup/state', { skipAuth: true });
  },
  status() {
    return request<SetupStatus>('/setup/status', { skipAuth: true });
  },
  saveAI(body: { provider: string; model: string; api_key: string; base_url: string }) {
    return request<{ ok: boolean }>('/setup/ai', { method: 'POST', body: JSON.stringify(body), skipAuth: true });
  },
  test() {
    return request<{ ok: boolean; message: string; seconds: number }>('/setup/test', { method: 'POST', skipAuth: true });
  },
  startOllama() {
    return request<{ ok: boolean }>('/setup/ollama/start', { method: 'POST', skipAuth: true });
  },
  useMySQL(body: { host: string; port: number; user: string; password: string; database: string }) {
    return request<{ ok: boolean; restart_needed: boolean }>('/setup/database/mysql', {
      method: 'POST', body: JSON.stringify(body), skipAuth: true,
    });
  },
  finish() {
    return request<{ ok: boolean }>('/setup/finish', { method: 'POST', skipAuth: true });
  },
  /** Streams the model download; calls onProgress with 0-100 (or null while preparing). */
  async pullModel(onProgress: (percent: number | null, status: string) => void): Promise<void> {
    const res = await fetch(`${BASE_URL}/setup/ollama/pull`, { method: 'POST' });
    if (!res.ok || !res.body) throw new ApiError('Download failed', res.status, 'Could not start the download.');
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) {
        if (!line.trim()) continue;
        const part = JSON.parse(line) as { status: string; total?: number; completed?: number; error?: string };
        if (part.status === 'error') throw new ApiError(part.error || 'Download failed', 500, part.error || 'Download failed');
        const percent = part.total ? Math.round(((part.completed || 0) / part.total) * 100) : null;
        onProgress(percent, part.status);
      }
    }
  },
};

export interface TeamMemberInfo {
  name: string;
  role: string;
  photo: string;
  url: string;
}

export interface SiteSettings {
  show_team: boolean;
  team_title: string;
  team_subtitle: string;
  team: TeamMemberInfo[];
}

/** Team photos are either files shipped in frontend/public/team, uploads served
 * by the backend (/api/v1/...), or a full https:// link. */
export function teamPhotoUrl(photo: string): string {
  if (photo.startsWith('/api/')) return `${ORIGIN_URL}${photo}`;
  return photo;
}

export const siteApi = {
  get() {
    return request<SiteSettings>('/site', { skipAuth: true });
  },
  saveTeam(body: SiteSettings) {
    return request<SiteSettings>('/site/team', { method: 'PUT', body: JSON.stringify(body), skipAuth: true });
  },
  uploadPhoto(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<{ photo: string }>('/site/team/photo', { method: 'POST', body: form, isFormData: true, skipAuth: true });
  },
};

export const api = {
  // Auth
  register(full_name: string, email: string, password: string) {
    return request<{ message: string; user_id: number }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ full_name, email, password }),
      skipAuth: true,
    });
  },
  login(email: string, password: string) {
    return request<{ access_token: string; refresh_token: string; user_id: number; full_name: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
      skipAuth: true,
    });
  },
  refresh(refresh_token: string) {
    return request<{ access_token: string; refresh_token: string }>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token }),
      skipAuth: true,
    });
  },
  logout(refresh_token: string) {
    return request<{ message: string }>('/auth/logout', {
      method: 'POST',
      body: JSON.stringify({ refresh_token }),
      skipAuth: true,
    });
  },
  getProfile() {
    return request<import('../types').UserProfile>('/auth/profile');
  },
  updateProfile(data: Partial<import('../types').UserProfile>) {
    return request<import('../types').UserProfile>('/auth/profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  },
  uploadProfilePicture(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<{ profile_picture: string }>('/auth/profile/picture', {
      method: 'POST',
      body: form,
      isFormData: true,
    });
  },

  // Resume
  uploadResume(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<import('../types').UploadResult>('/resume/upload', {
      method: 'POST',
      body: form,
      isFormData: true,
    });
  },
  rankCvs(jobDescription: string, files: File[]) {
    const form = new FormData();
    form.append('job_description', jobDescription);
    files.forEach((f) => form.append('files', f));
    return request<import('../types').RankResult>('/recruiter/rank', {
      method: 'POST',
      body: form,
      isFormData: true,
    });
  },
  myResumes(page = 1, pageSize = 10) {
    return request<{ 
      items: import('../types').ResumeListItem[];
      resumes: { id: number; result_id: number | null; file_path:string; uploaded_at: string }[];
      total: number; 
      page: number; 
      page_size: number; 
      pages: number }>(`/resume/my-resumes?page=${page}&page_size=${pageSize}`);
  },
  getResult(result_id: number) {
    return request<import('../types').UploadResult>(`/resume/results/${result_id}`);
  },
  compareResumes(result_id_from: number, result_id_to: number) {
    return request<import('../types').CompareResult>(`/resume/compare?result_id_from=${result_id_from}&result_id_to=${result_id_to}`);
  },

  // Critique
  critique(result_id: number, job_description: string) {
    return request<import('../types').Critique>('/resume/critique', {
      method: 'POST',
      body: JSON.stringify({ result_id, job_description }),
    });
  },

  // Recommend
  recommend(result_id: number) {
    return request<import('../types').Recommend>('/resume/recommend', {
      method: 'POST',
      body: JSON.stringify({ result_id }),
    });
  },

  // Writing help
  improveResume(result_id: number, job_description = '') {
    return request<import('../types').ImproveResult>('/resume/improve', {
      method: 'POST',
      body: JSON.stringify({ result_id, job_description }),
    });
  },
  improvedResumeDocx(result_id: number, summary: string, entries: { id: string; text: string }[]) {
    return request<Blob>('/resume/improve/docx', {
      method: 'POST',
      body: JSON.stringify({ result_id, summary, entries }),
      asBlob: true,
    });
  },
  coverLetter(result_id: number, job_description: string, company: string, role: string, tone: string) {
    return request<{ ai: boolean; text: string }>('/resume/cover-letter', {
      method: 'POST',
      body: JSON.stringify({ result_id, job_description, company, role, tone }),
    });
  },
  coverLetterDocx(result_id: number, text: string) {
    return request<Blob>('/resume/cover-letter/docx', {
      method: 'POST',
      body: JSON.stringify({ result_id, text }),
      asBlob: true,
    });
  },

  // Interview Prep
  interviewPrep(result_id: number, job_description = '') {
    return request<import('../types').InterviewPrep>('/resume/interview-prep', {
      method: 'POST',
      body: JSON.stringify({ result_id, job_description }),
    });
  },

  // Chatbot
  askChatbot(result_id: number | null, message: string, history: import('../types').ChatMessage[]) {
  return request<{ 
    response?: string;
    message?: string;
    context?: {
      name?: string;
      ats_score?: number;
    };
  }>('/chatbot/chat', {
    method: 'POST',
    body: JSON.stringify({
      result_id,
      message,
      history,
    }),
  });
},

  // Guest Chatbot
  askGuestChatbot(
  result_id: number | null,
  message: string,
  history: import('../types').ChatMessage[]) {
  return request<{
    response?: string;
    message?: string;
    context?: {
      name?: string;
      ats_score?: number;
    };
  }>('/chatbot/guest/chat', {
    method: 'POST',
    body: JSON.stringify({
      result_id,
      message,
      history,
    }),
    skipAuth: true,
  });
},

  // Guest
  guestAnalyse(file: File) {
    const form = new FormData();
    form.append('file', file);
    return request<import('../types').UploadResult>('/guest/analyze', {
      method: 'POST',
      body: form,
      isFormData: true,
      skipAuth: true,
    });
  },
};
