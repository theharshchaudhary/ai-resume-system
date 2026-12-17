import type { StoredResult } from '@/types';

// Canned example shown only when a visitor explicitly clicks "View offline demo" —
// e.g. the backend or local Ollama isn't reachable during a presentation. Never
// substituted automatically; ResultsPage always labels this clearly as demo data.
export const DEMO_GUEST_RESULT: StoredResult = {
  result_id: 0,
  resume_id: 0,
  is_demo: true,
  parsed_data: {
    personal_info: {
      name: 'Alex Sharma',
      email: 'alex.sharma@example.com',
      phone: '+977-9800000000',
      linkedin: 'https://linkedin.com/in/alex-sharma',
      github: 'https://github.com/alex-sharma',
      portfolio: '',
    },
    education: [
      { degree: 'Bachelor of Engineering in Software Engineering', institution: 'Sample Institute of Technology', year: '2022 - 2026', gpa: '3.7' },
    ],
    experience: [
      { title: 'Software Engineering Intern', company: 'Sample Tech Pvt. Ltd.', duration: 'Jun 2025 - Aug 2025', description: 'Built and shipped internal tooling used by the engineering team, working across the stack in a small agile group.' },
    ],
    skills: ['React.js', 'TypeScript', 'Python', 'FastAPI', 'SQL', 'Git', 'REST APIs', 'Tailwind CSS'],
    projects: [
      { name: 'Campus Event Finder', description: 'A full-stack web app for discovering and RSVPing to campus events, with a recommendation feed based on past attendance.', technologies: ['React', 'FastAPI', 'PostgreSQL'] },
      { name: 'Expense Tracker CLI', description: 'A command-line budgeting tool with monthly summaries and CSV export.', technologies: ['Python'] },
    ],
    certifications: [
      { name: 'AWS Academy Cloud Foundations', issuer: 'AWS', year: '2025' },
    ],
  },
  profile: {
    scores: {
      leadership: 58,
      problem_solving: 72,
      communication: 65,
      adaptability: 80,
      technical_depth: 74,
      composite: 70,
      candidate_level: 'fresher',
    },
    narrative: 'This is a sample analysis shown in offline demo mode. Alex is a fresher-level candidate with solid full-stack fundamentals, demonstrated through two independent projects and one internship. Strongest areas are adaptability and technical depth; leadership signals are the area with the most room to grow.',
  },
};
