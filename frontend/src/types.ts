// API response shapes

export interface PersonalInfo {
  name: string;
  email: string;
  phone: string;
  linkedin: string;
  github: string;
  portfolio: string;
}

export interface Education {
  degree: string;
  institution: string;
  year: string;
  gpa?: string;
}

export interface Experience {
  title: string;
  company: string;
  duration: string;
  description: string;
}

export interface Project {
  name: string;
  description: string;
  technologies: string[];
}

export interface Certification {
  name: string;
  issuer: string;
  year: string;
}

export interface ParsedData {
  personal_info: PersonalInfo;
  education: Education[];
  experience: Experience[];
  skills: string[];
  projects: Project[];
  certifications: Certification[];
}

export interface Scores {
  leadership: number;
  problem_solving: number;
  communication: number;
  adaptability: number;
  technical_depth: number;
  composite: number;
  candidate_level: string;
}

export interface Profile {
  scores: Scores;
  narrative: string;
}

export interface UploadResult {
  result_id: number;
  resume_id: number;
  parsed_data: ParsedData;
  profile: Profile;
}

export interface StoredResult {
  result_id: number;
  resume_id: number;
  parsed_data: ParsedData;
  profile: Profile;
  uploaded_at?: string;
  is_demo?: boolean;
}

export interface ResumeListItem {
  resume_id: number;
  result_id: number;
  file_name: string;
  uploaded_at: string;
}

export interface CritiqueItem {
  requirement: string;
  /** 0-1: share of the requirement found in the resume */
  similarity: number;
  optional?: boolean;
}

export interface MatchItem {
  requirement: string;
  optional: boolean;
  coverage: number;
}

/** ATS match: deterministic, same resume + same job description = same score. */
export interface AtsMatch {
  score: number;
  verdict: string;
  total: number;
  matched: MatchItem[];
  partial: MatchItem[];
  missing: MatchItem[];
}

export interface Critique {
  jd_requirements: string[];
  match?: AtsMatch;
  gaps: {
    high: CritiqueItem[];
    medium: CritiqueItem[];
    low: CritiqueItem[];
  };
  suggestions: {
    high: string[];
    medium: string[];
    low: string[];
  };
}

export interface JobRecommendation {
  job_id: number;
  title: string;
  company: string;
  location: string;
  domain: string;
  similarity_score: number;
  compatibility_percent: number;
  explanation: string;
  matched_skills?: string[];
}

export interface Recommend {
  recommendations: JobRecommendation[];
}

export interface InterviewQuestion {
  question: string;
  key_points: string;
}

export interface InterviewPrep {
  candidate_level: string;
  technical: InterviewQuestion[];
  behavioral: InterviewQuestion[];
}

export interface CompareScores {
  leadership: number;
  problem_solving: number;
  communication: number;
  adaptability: number;
  technical_depth: number;
  composite: number;
}

export interface CompareSnapshot {
  result_id: number;
  analysed_at: string;
  scores: CompareScores;
}

export interface CompareResult {
  from: CompareSnapshot;
  to: CompareSnapshot;
  score_deltas: CompareScores;
  skills_added: string[];
  skills_removed: string[];
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface UserProfile {
  user_id?: number;
  full_name: string;
  email?: string;
  bio?: string;
  target_job?: string;
  location?: string;
  linkedin_url?: string;
  github_url?: string;
  profile_picture?: string;
}

export const TRAIT_KEYS: { key: keyof Pick<Scores, 'leadership' | 'problem_solving' | 'communication' | 'adaptability' | 'technical_depth'>; label: string }[] = [
  { key: 'leadership', label: 'Leadership' },
  { key: 'problem_solving', label: 'Problem Solving' },
  { key: 'communication', label: 'Communication' },
  { key: 'adaptability', label: 'Adaptability' },
  { key: 'technical_depth', label: 'Technical Depth' },
];

/** Recruiter mode: one row per CV, best match first. */
export interface RankedCandidate {
  rank: number;
  file: string;
  name: string;
  email: string;
  phone: string;
  score: number;
  verdict: string;
  found: number;
  total: number;
  matched: string[];
  partial: string[];
  missing: string[];
  skills: string[];
  experience_count: number;
}

export interface RankResult {
  requirements: { text: string; optional: boolean }[];
  candidates: RankedCandidate[];
  failed: { file: string; error: string }[];
}

/** Fix-my-resume: one experience or project entry, before and after. */
export interface ImproveItem {
  id: string;
  section: 'experience' | 'project';
  title: string;
  before: string[];
  after: string[];
  tips: string[];
}

export interface ImproveResult {
  ai: boolean;
  summary: string;
  items: ImproveItem[];
  missing: string[];
}
