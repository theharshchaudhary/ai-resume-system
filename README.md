<div align="center">

# AI Multi-Agent Resume Analysis & Job Recommendation System

**A privacy-first, four-agent AI platform that parses, scores, critiques, rewrites and matches resumes to jobs, writes cover letters and ranks CVs for recruiters — running entirely on your own computer with a local LLM (or, optionally, a cloud API of your choice).**

**Windows: download, double-click `START.bat`, follow the setup page.** [How to install ↓](#️-installation)

Built as a Major Project for the Bachelor of Software Engineering at Nepal College of Information Technology (Pokhara University), and evaluated end-to-end against 57 real and disclosed-synthetic resumes across 8 professional domains.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?logo=typescript&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-LLaMA%203.2-000000?logo=ollama&logoColor=white)
![CrewAI](https://img.shields.io/badge/CrewAI-Multi--Agent-FF6F00)
![SQLite](https://img.shields.io/badge/SQLite-default%20·%20MySQL%20optional-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-70%20backend%20%C2%B7%2014%20frontend-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

</div>

---

## 📑 Table of Contents

- [🎯 The Problem](#-the-problem)
- [🚀 Features](#-features)
- [📸 Screenshots](#-screenshots)
- [🏗️ Architecture](#️-architecture)
- [📦 Tech Stack](#-tech-stack)
- [⚙️ Installation](#️-installation)
- [🏃 Usage](#-usage)
- [🧪 Testing](#-testing)
- [📈 Evaluation & Results](#-evaluation--results)
- [🗺️ System Diagrams](#️-system-diagrams)
- [⚠️ Known Limitations](#️-known-limitations)
- [🔭 Future Work](#-future-work)
- [🤝 Contributing](#-contributing)
- [🎓 Academic Information](#-academic-information)
- [📄 License](#-license)

---

## 🎯 The Problem

Every year, over **500,000 young Nepalis** enter a job market with almost no structured career-matching infrastructure (ILO, 2023) — more than 400,000 filed for foreign employment permits in a single year, a proxy for how little the domestic system absorbs its own graduates (DoFE, 2022). The automated screening tools available to Nepali companies are built for Western hiring markets: they don't recognize NEB/+2 qualifications or Pokhara University transcripts, and a qualified graduate describing real experience in locally familiar terms can be filtered out before a human ever sees the application. Across the border, India graduates upward of 1.5 million engineers a year, yet fewer than half are deemed industry-ready (Wheebox, 2023) — and over 75% of resumes region-wide never reach a human evaluator at all (LinkedIn, 2022).

What candidates are left with is **silence** — no structured feedback, no sense of where they fell short, no guidance on what to fix.

This project is a remedy: a four-agent AI pipeline — **Parser → Profiler → Critique → Recommendation** — that turns a raw resume (PDF, scanned PDF or Word) into structured data, a behavioral trait profile, a prioritized improvement plan against a real job description, and explainable job matches, entirely on **locally-hosted infrastructure** (LLaMA 3.2 via Ollama) so it works regardless of connectivity or cloud access — a deliberate design response to the same infrastructure gap the problem statement describes.

---

## 🚀 Features

- **Four-agent sequential pipeline** — Parser → Profiler → Critique → Recommendation, coordinated by a CrewAI Controller Agent, each independently callable via REST
- **Fully local inference** — Ollama + LLaMA 3.2 for every LLM call; resumes never leave the machine. Computers that can't run a local model can switch to a cloud API (Groq, Gemini, OpenAI, Claude, Grok, OpenRouter, or any OpenAI-compatible URL) on the setup page, with the privacy trade-off stated up front
- **install.php-style setup page** — checks the system, starts Ollama and downloads the model with a progress bar, tests the AI connection, and lets you set the team shown on the home page; `START.bat` / `start.sh` install everything on first run
- **Works when the AI is offline** — every agent has a rule-based fallback, so analysis still completes (with simpler wording) if the model is unavailable
- **Deterministic behavioral scoring** — Leadership, Problem Solving, Communication, Adaptability, and Technical Depth scored via a custom weighted algorithm over linguistic signals (action verbs, quantified outcomes, sentence complexity) — not an LLM guess, and scored from stable rule-extracted text so the same resume scores identically on every run
- **Rule-based parsing** — section detection plus a word-boundary-matched controlled skill vocabulary extract skills, tools, institutions, degrees, and job titles (a spaCy NER trainer is included in `backend/app/ner/` for future use)
- **ATS match %** — paste a job description and get a score plus a checklist of every requirement: found, partly there, or missing (nice-to-have items count half). Rule-based, so the same resume and job always give the same score; gaps are prioritized High/Medium/Low from the same checklist
- **Fix my resume** — rewrites experience and project bullets and writes a summary (tailored to a job post if you paste one), shows before/after side by side, lets you edit everything, and downloads a clean one-column **Word (.docx)** resume. Without AI it still applies rule-based fixes (strong opening verbs, tips to add numbers)
- **Cover letter generator** — company, job title and tone (professional / friendly / confident); built only from facts in the resume and told which requirements the candidate lacks so it never claims them. Copy it or download it as .docx; a template letter is used when no AI is set up
- **Recruiter mode** — paste one job description, drop up to 20 CVs, get them ranked by match % with found/missing requirements per candidate and a CSV export. CVs are parsed from temp files and never stored
- **PDF, scanned PDF and Word uploads** — text PDFs are read directly, scanned/photo PDFs go through bundled OCR (RapidOCR, no extra install), and `.docx` files are read in reading order including tables and links
- **Search real openings** — every job match links to the same search on Merojob, JobsNepal, Kumarijob and LinkedIn (Nepal)
- **Explainable job recommendations** — TF-IDF cosine similarity (α=0.70) blended with behavioral fit (β=0.30) against a curated job corpus, with each match citing the actual overlapping skills driving its compatibility score — and an honest "no real match" fallback instead of a fabricated explanation
- **AI interview-prep and resume-comparison tools** — generates candidate-specific interview questions and diffs two of a user's own analysed resumes
- **Guest mode** — analyze a resume with no signup required, including a guest chat endpoint
- **Hardened auth** — JWT access/refresh tokens with rotation-on-use (each refresh revokes the previous token via a tracked `jti`), timing-safe brute-force lockout, per-route rate limiting, and IDOR-safe resume/result ownership checks on every route (a mismatched ID returns 404, not 403)
- **Upload hardening** — extension, size-limit, and magic-byte MIME sniffing (not just the client's `Content-Type` header) plus filename sanitization before anything touches disk
- **Full audit trail** — login, upload, analysis, and chat events persisted to the database
- **AI career-coach chatbot** — grounded in the user's own scores and critique history
- **Auto-generated API docs** — interactive Swagger UI and ReDoc via FastAPI's OpenAPI schema

---

## 📸 Screenshots

All screenshots use the made-up sample files in [`samples/`](samples/).

| | |
|---|---|
| ![Home page](docs/screenshots/home.png) **Home page** | ![Setup page](docs/screenshots/setup.png) **Setup page:** system check, local or cloud AI, your own team |
| ![ATS match](docs/screenshots/ats.png) **ATS match %** with a checklist of every requirement | ![Fix my resume](docs/screenshots/fix-my-resume.png) **Fix My Resume:** before/after, editable, Word download |
| ![Cover letter](docs/screenshots/cover-letter.png) **Cover letter** from the resume's own facts | ![Recruiter mode](docs/screenshots/recruiter.png) **Recruiter mode:** 20 CVs ranked against one job |
| ![Resume summary](docs/screenshots/summary.png) **Parsed resume summary** | ![Job matches](docs/screenshots/job-matches.png) **Job matches** with Merojob, JobsNepal, Kumarijob and LinkedIn searches |

---

## 🏗️ Architecture

```mermaid
flowchart TD
    A["React + TypeScript Frontend"] -->|"REST · JWT"| B["FastAPI Backend"]
    B --> K["CrewAI Controller Agent"]
    K --> C["Parser Agent"]
    K --> D["Profiler Agent"]
    K --> E["Critique Agent"]
    K --> F["Recommendation Agent"]
    C --> H["Rule-Based Extraction"]
    C --> G[("Ollama + LLaMA 3.2<br/>or a cloud API")]
    D --> G
    E --> G
    F --> I["scikit-learn TF-IDF"]
    F --> G
    B --> J[("SQLite · or MySQL")]
```

Each agent receives the validated output of its predecessor and is also a plain Python function callable independently from its corresponding FastAPI route — the Controller Agent handles dispatch and handoff, but there's no hidden orchestration layer between a direct request and the underlying logic. With the default local AI, no agent at any stage makes a network call outside the local machine.

---

## 📦 Tech Stack

### Backend

| Layer | Technology |
|---|---|
| Language / Framework | Python 3.11, FastAPI, Uvicorn |
| ORM / Database | SQLAlchemy 2.0 → SQLite (default) or MySQL / MariaDB via PyMySQL |
| Auth | `python-jose` (JWT), `passlib` + `bcrypt` |
| Rate limiting | `slowapi` (per-route limits for auth, guest, upload, and agent-invoking endpoints) |
| AI / ML | Ollama (LLaMA 3.2), CrewAI, scikit-learn; optional cloud APIs via `openai` / `anthropic` SDKs |
| Document parsing | `pdfplumber`, `python-docx`, `rapidocr` + `pypdfium2` (OCR for scanned PDFs) |
| Testing | `pytest`, `pytest-asyncio`, `locust` (load testing) |

### Frontend

| Layer | Technology |
|---|---|
| Framework | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS |
| State / Routing | Custom hash-based router + React Context API (Auth / Result / Router / Toast) |
| Icons | `lucide-react` |
| Testing | Vitest, React Testing Library, jsdom |

---

## ⚙️ Installation

### Quick start (no coding needed)

1. **Download** — on this page click **Code → Download ZIP**, then unzip it (right-click → *Extract All*).
2. **Install Python 3.12** from [python.org](https://www.python.org/downloads/) — on Windows, tick **"Add python.exe to PATH"** in the installer. (3.11 and 3.13 work too; 3.14 isn't supported by the AI libraries yet.)
3. **Start it** —
   - **Windows:** double-click **`START.bat`**
   - **Mac / Linux:** open a terminal in the folder and run `bash start.sh`

   The first start installs everything it needs (5–15 minutes depending on your internet); after that it opens in seconds.
4. Your browser opens the **setup page**, which walks you through:
   - **System check** — Python, database (SQLite, nothing to install), upload folder.
   - **Choose the AI** —
     - **Local AI (recommended):** install [Ollama](https://ollama.com/download), then click *Start* and *Download* (≈2 GB, one time). Private and free; no graphics card needed — on a normal laptop CPU a full analysis takes about 1–2 minutes.
     - **Cloud API:** for computers that can't run a local model — paste a key from Groq or Gemini (both have free tiers), OpenAI, Claude, Grok, OpenRouter or any OpenAI-compatible API. ⚠️ This turns off the project's main feature: resume text is sent to that company, and paid APIs cost money.
   - **Your team (optional)** — names, roles, photos and links shown in the "Built by" section of the home page.
5. Click **Open the app**, then try it with [`samples/sample-resume.pdf`](samples/) and the sample job description.

Keep the black START window open while you use the app; closing it stops the app. To open the setup page again later, go to `http://localhost:8000/#/setup` on the same computer.

<details>
<summary><b>Optional: use MySQL / XAMPP instead of SQLite</b></summary>

Start MySQL in XAMPP, open the setup page, click **Use MySQL instead**, enter the details and **Test and save** — the database is created for you. Restart `START.bat` to switch.
</details>

### Developer setup

**Prerequisites:** Python 3.11–3.13, Node 18+, optionally [Ollama](https://ollama.com).

```bash
git clone https://github.com/theharshchaudhary/ai-resume-system.git
cd ai-resume-system/backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux
pip install -r requirements-dev.txt   # app + test tools (requirements.txt = app only)
```

`backend/.env` is created automatically on first run (random `SECRET_KEY`, SQLite in `backend/data/`). Every setting is listed in [`backend/.env.example`](backend/.env.example); the setup page edits the AI ones for you.

```bash
cd ../frontend
npm install
```

The built page in `frontend/dist` is committed on purpose so ZIP downloads work without Node.js — run `npm run build` before committing frontend changes. Deploying the frontend separately from the backend is covered in [DEPLOYMENT.md](DEPLOYMENT.md).

**Optional — train the NER model.** `backend/app/ner/` can train a spaCy model on the hand-annotated examples (`python -m app.ner.train_model`, ~426 MB output, gitignored). The running parser doesn't need it: extraction is rule-based with a controlled skill vocabulary.

---

## 🏃 Usage

### Run everything as one app (like START.bat does)
```bash
cd frontend && npm run build && cd ../backend
uvicorn app.main:app --port 8000
```
Open `http://localhost:8000` — the backend serves the built page and the API together.

### Run with live reload while developing
```bash
cd backend && uvicorn app.main:app --reload      # API on :8000
cd frontend && npm run dev                       # page on :5173
```
- API base: `http://127.0.0.1:8000/api/v1`
- Interactive Swagger docs: `http://127.0.0.1:8000/api/v1/docs`
- ReDoc: `http://127.0.0.1:8000/api/v1/redoc`
- Health check: `http://127.0.0.1:8000/health`

### Key API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Create an account |
| POST | `/api/v1/auth/login` | Log in, receive access + refresh tokens |
| POST | `/api/v1/auth/refresh` | Rotate a refresh token for a new pair |
| POST | `/api/v1/auth/logout` | Revoke a refresh token |
| GET/PUT | `/api/v1/auth/profile` | Get / update the current user's profile |
| POST | `/api/v1/resume/upload` | Upload a resume (PDF, scanned PDF or .docx) for full analysis |
| GET | `/api/v1/resume/my-resumes` | Paginated resume/analysis history |
| GET | `/api/v1/resume/results/{result_id}` | Fetch a previously analysed result |
| POST | `/api/v1/resume/critique` | ATS match % and gap analysis against a job description |
| POST | `/api/v1/resume/improve` | Rewritten bullets and summary (before/after) |
| POST | `/api/v1/resume/improve/docx` | Download the (edited) resume as a Word file |
| POST | `/api/v1/resume/cover-letter` | Write a cover letter for a job |
| POST | `/api/v1/resume/cover-letter/docx` | Download a cover letter as a Word file |
| POST | `/api/v1/recruiter/rank` | Rank up to 20 CVs against one job description (nothing stored) |
| POST | `/api/v1/resume/recommend` | Get explainable job recommendations |
| POST | `/api/v1/resume/interview-prep` | Generate AI interview questions for an analysed resume |
| GET | `/api/v1/resume/compare` | Compare two of the user's own analysed resumes |
| POST | `/api/v1/resume/crew/analyze` | Run the full CrewAI multi-agent pipeline end-to-end |
| POST | `/api/v1/guest/analyze` | Analyse a resume with no account |
| POST | `/api/v1/chatbot/chat` | Ask the AI career coach about your resume |
| POST | `/api/v1/chatbot/guest/chat` | Ask the AI career coach with no account |

### Example: register, log in, upload
```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Harsh Chaudhary","email":"harsh@example.com","password":"secret123"}'

curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"harsh@example.com","password":"secret123"}'
# → { "access_token": "...", "refresh_token": "...", "token_type": "bearer" }

curl -X POST http://127.0.0.1:8000/api/v1/resume/upload \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@resume.pdf;type=application/pdf"
```

---

## 🧪 Testing

### Backend
```bash
cd backend
pytest tests/ -v      # needs requirements-dev.txt
```
**70 tests**, run against an isolated SQLite database (see `tests/conftest.py`) — no MariaDB connection required. Covers registration/login flows, cross-user authorization (IDOR) checks, refresh-token rotation and revocation, brute-force lockout, resume endpoints, PDF/OCR/Word text extraction, ATS matching, recruiter ranking, the resume rewrite and cover letter fallbacks, Word file output, and agent unit tests. Tests never call an AI model.

### Frontend
```bash
cd frontend
npm run test        # Vitest unit tests (14 tests)
npm run typecheck   # tsc --noEmit
npm run lint        # ESLint
npm run build       # production build sanity check
```

### Load testing
```bash
cd backend
locust -f tests/locustfile.py
```
A separate, non-automated Locust script for concurrent-user benchmarking — see [Evaluation & Results](#-evaluation--results) for a real run against this exact script.

---

## 📈 Evaluation & Results

> **This section reports genuine, executed measurements — including where the system missed its own proposed targets — rather than reframing the evaluation until it looked better.** The full methodology, ground-truth construction, and every number below are reproducible from `backend/scripts/evaluate_metrics_expanded.py` and `backend/scripts/benchmark_performance.py`.

### Methodology

- **57 resumes** spanning **8 professional domains** — software/IT, HR, finance/banking, sales/marketing, hospitality/tourism, civil engineering, development sector/NGO, and general administration/operations.
- **39 real, hand-collected resumes** from consenting personal contacts, plus **18 disclosed AI-generated synthetic resumes** used only to fill out thin domains (hospitality, banking, civil engineering, development sector) — always labeled as synthetic, never presented as real.
- Ground truth (skill lists and trait bands) was hand-transcribed by reading each resume's raw text **before** running the system, to avoid the system's own output anchoring the judgment.
- Trait-band ground truth (minimal/low/moderate/high) was coded across all **57 resumes × 5 traits = 285 rated items** using a structured rubric; independent inter-rater validation of this ground truth is scoped as future work.

### Results vs. proposed targets

| Evaluation Area | Proposed Target | Achieved | Status |
|---|---|---|---|
| Resume Parsing F1 | > 0.85 | **0.508** | Not met — 46% relative improvement (0.347 → 0.508) from 5 fixed defects; residual gap traced to formatting diversity, not vocabulary |
| Trait Scoring — Cohen's Kappa | > 0.70 | **0.123** | Not met — root-caused to an upstream experience-extraction gap, not the scoring lexicon itself |
| Recommendation Precision@5 / NDCG@5 | Qualitative | **0.421 / 0.601** | Below target; domain-membership relevance methodology detailed below |

<details>
<summary><strong>Resume Parsing — Precision / Recall / F1 (click to expand)</strong></summary>

| Metric | Value |
|---|---|
| Precision | 0.611 |
| Recall | 0.548 |
| F1 Score | 0.508 |

Ground truth: technical (hard/tool) skills genuinely stated in each resume, sourced from an explicit skills section or, on prose-heavy non-technical resumes, from clearly stated skill evidence elsewhere. Soft skills are excluded throughout.

This evaluation directly found and fixed **five real parser defects**, all now resolved and covered by the test suite:
1. **Section-truncation bug** — a wrapped sentence fragment coincidentally matched a section-header keyword, silently truncating whatever section was actually being read mid-sentence.
2. **Single-letter skill false-positive** — single-letter vocabulary entries ("C", "R") matched almost any text under the original substring check; fixed with word-boundary matching.
3. **Narrow header recognition** — the skills-section detector only recognized literal headers like "Skills"/"Technologies", missing real-world variants ("Core Competencies", "Technical Proficiencies"), silently dropping entire skills sections.
4. **Software/IT-only vocabulary** — the controlled skill vocabulary and its NER whitelist companion were scoped entirely to tech terms, so non-technical resumes (finance, HR, hospitality, civil engineering) had structurally no path to a nonzero skill match; extended with domain-specific hard-skill vocabulary.
5. **Dense multi-role entries dropped entirely** — the experience parser rejected any line longer than eight words and required specific date patterns, silently dropping entire senior-candidate entries (title + company + bullets) formatted on a single dense line; fixed with combined-line handling and expanded date-pattern recognition (including "Till Date").

Splitting by source: real hand-collected resumes average **F1 = 0.498** vs. **F1 = 0.532** for clean, single-column synthetic resumes — confirming that formatting diversity, not vocabulary coverage, is the dominant bottleneck.
</details>

<details>
<summary><strong>Trait Scoring — Cohen's Kappa (click to expand)</strong></summary>

| Metric | Achieved | Proposed Target |
|---|---|---|
| Exact band agreement | 0.277 | — |
| Cohen's Kappa (linear-weighted) | **0.123** | > 0.70 |

The one proposed target the system does not meet — reported plainly. Two genuine defects were found and fixed during this measurement: a **scoring non-determinism bug** (the Profiler Agent was scoring from LLM-rewritten, non-reproducible text — fixed by scoring from the stable, rule-extracted text instead) and **narrow Leadership/Communication lexicons** missing noun/title/gerund forms ("Coordinator", "Lead", "mentoring") alongside verb forms ("coordinated", "mentored"). Together these moved Kappa from 0.094 → 0.123.

The root cause is upstream of the scoring lexicon: the Profiler Agent scores from the Parser Agent's already-extracted experience text, so when the Parser fails to extract a candidate's experience bullets (see parser defect #5 above), the Profiler never sees the leadership language at all — regardless of lexicon quality. A 12-year HR Director scoring "minimal" leadership despite an unambiguous title and team-management history illustrates this concretely. **Lemmatizing the trait lexicons alone would not fix this** — more robust experience-section extraction is the actual next step (see [Future Work](#-future-work)).
</details>

<details>
<summary><strong>Recommendation Quality — Precision@5 / NDCG@5 (click to expand)</strong></summary>

| Metric | Achieved (avg. over 57 resumes) |
|---|---|
| Precision@5 | 0.421 |
| NDCG@5 | 0.601 |

Relevance judged by domain-set membership (e.g. a Finance/Banking candidate's relevant set includes Finance, Banking, Fintech, and Risk Management corpus domains) — a disclosed proxy chosen because manually judging relevance for 57 × 5 = 285 individual recommendations wasn't feasible within the evaluation timeline. 0.400 for the 39 real resumes alone, 0.467 for the 18 synthetic.
</details>

<details>
<summary><strong>Performance — single-request latency and concurrent load (click to expand)</strong></summary>

**Single-request latency** (single machine, sequential requests):

| Endpoint | n | Mean |
|---|---|---|
| `GET /health` | 5 | 0.19s |
| `POST /auth/login` | 3 | 0.20s |
| `GET /resume/my-resumes` | 5 | 0.01s |
| `POST /resume/upload` (full parse + profile + LLM narrative pipeline) | 3 | 4.23s |
| `POST /resume/critique` | 1 | 0.56s |
| `POST /resume/recommend` (TF-IDF match + 5× LLM explanations) | 1 | 8.53s |
| `POST /resume/interview-prep` (LLM question generation) | 1 | 12.59s |
| `POST /chatbot/chat` (LLM inference) | 1 | 1.63s |

LLM-backed endpoints dominate response time — the direct tradeoff of the "no external AI APIs" constraint.

**Concurrent load** — a 3-minute headless Locust run against the live server, 20 concurrent simulated users ramping at 4/s: **1,539 requests served, 8.6 req/s aggregate, 190ms median / 1.1s p95 across all endpoints.** Two rate-limited endpoints (`/resume/my-resumes`, `/chatbot/guest/chat`) show high "failure" rates in the raw table — every one of those 253 failures was a `429 Too Many Requests`, an expected consequence of the IP-keyed rate limiter (all 20 simulated Locust users share one machine, hence one IP, hence one rate-limit bucket). Every endpoint *without* a per-route limit sustained all 20 concurrent users for the full run with a **0% failure rate** — the limiter working exactly as designed, not a backend capacity ceiling.
</details>

### Why the honest numbers, not the flattering ones

An earlier internal evaluation on a **4-resume convenience sample** (software-engineering resumes only) reported near-perfect scores (F1 0.951, Precision@5 1.00). Scaling the same methodology to 57 resumes across 8 domains — the evaluation now reported above — surfaced that those numbers didn't generalize past the system's best-case domain, and found five real parser defects a smaller sample would have missed entirely. That gap, and the root-cause analysis behind it, **is the project's actual contribution** alongside the system itself.

---

## 🗺️ System Diagrams

<table>
<tr>
<td width="50%"><img src="documentations/diagrams/System%20Workflow%20Diagram.png" alt="System Workflow Diagram" width="100%"></td>
<td width="50%"><img src="documentations/diagrams/Use%20case%20diagram.png" alt="Use Case Diagram" width="100%"></td>
</tr>
<tr>
<td align="center"><em>System Workflow</em></td>
<td align="center"><em>Use Case Diagram</em></td>
</tr>
<tr>
<td width="50%"><img src="documentations/diagrams/ER%20Diagram.png" alt="ER Diagram" width="100%"></td>
<td width="50%"><img src="documentations/diagrams/Sequence%20Diagram.png" alt="Sequence Diagram" width="100%"></td>
</tr>
<tr>
<td align="center"><em>Entity-Relationship Diagram</em></td>
<td align="center"><em>Sequence Diagram</em></td>
</tr>
</table>

Full diagram set (including per-agent workflow diagrams, activity diagram, and Gantt chart) is in the [documentations](documentations/) folder.

---

## ⚠️ Known Limitations

Documented deliberately, not discovered by a reviewer — the [Evaluation & Results](#-evaluation--results) section above is the primary source for these; only the essential root cause is repeated here:

- **Resume parsing does not generalize past clean, single-column, software-engineer-style resumes.** F1 = 0.508 against a > 0.85 target. Real hand-collected resumes across 8 domains scored measurably lower (F1 = 0.498) than clean synthetic ones (F1 = 0.532) — the rule-based section- and experience-entry detection is the bottleneck, not skill-vocabulary coverage.
- **Trait scoring (Cohen's Kappa = 0.123 against a > 0.70 target) is upstream-bottlenecked by parsing, not the scoring lexicon.** The Profiler Agent only sees the experience text the Parser Agent successfully extracted — when extraction misses a candidate's leadership/achievement language, no amount of lexicon tuning recovers it. See the Trait Scoring section above for a concrete example.
- **Job recommendation compatibility % blends two signals unevenly at the extremes.** `compute_job_matches` combines TF-IDF similarity (70%) with overall resume quality (30%) by design — a resume with a high composite score but zero keyword overlap can still show a non-trivial compatibility percentage, since the quality term doesn't gate on relevance.
- **OCR is slower and reads only the first 5 pages.** A scanned PDF takes about 3 seconds per page; old `.doc` files are not supported (save as `.docx` or PDF).
- **AI rewrites and cover letters must be checked.** Prompts forbid invented facts and the cover letter is told what the candidate lacks, but small local models still sometimes reword a fact wrongly; the UI says so next to every result.
- **The job corpus is static.** Each match links to a live search on Merojob, JobsNepal, Kumarijob and LinkedIn, but the matches themselves come from the curated corpus, not live listings.
- **Chat context is device-local, not server-persisted.** Conversation history for the floating assistant is scoped per-resume in `localStorage`, not a database table — a deliberate scope decision, not a bug.
- **Trait-band ground truth (used for the Kappa measurement) has not yet had independent inter-rater validation** — it reflects one structured, rubric-based coding pass.

---

## 🔭 Future Work

Directions identified directly by the evaluation in this report, in priority order:

1. **Robustify experience-entry and section-boundary detection** — title-first vs. company-first ordering, keyword-less job titles, dense single-line multi-role entries, non-standard section headers. Identified as the single highest-leverage fix: it's the upstream root cause limiting *both* parsing F1 and trait-scoring Kappa, ahead of further lexicon tuning.
2. **Live job-portal data** (e.g. Merojob) to replace the static curated corpus (today the app links out to search pages).
3. **Template choice for the Word resume** (two-column, compact) and PDF export.
4. **System Usability Scale (SUS) study** with a 15–20 participant student cohort.
5. **Independent inter-rater validation** of the 57-resume trait-band ground truth, plus continued collection of real (non-synthetic) resumes in currently-thin domains (civil engineering, development sector, banking).
6. **Formal hardware-tier benchmarking** (entry-level / mid-range / high-spec) to establish minimum viable deployment requirements.
7. **Blind comparative evaluation** of AI-generated vs. expert-authored improvement suggestions.

---

## 🤝 Contributing

1. Fork the repo and make your change on a branch in your fork
2. Match existing patterns — Pydantic request/response models in `backend/app/schemas.py`, business logic in `backend/app/services/`, and an ownership check (`Resume.user_id == current_user`) on any new resume-scoped route
3. Add/update tests: `pytest` for backend changes, `vitest` for frontend changes
4. Before opening a PR, verify: `pytest tests/ -v`, `npm run typecheck`, `npm run lint`, and `npm run build` all pass
5. Open a PR with a clear description of the change and how it was tested

---

## 🎓 Academic Information

<div align="center">

| | |
|---|---|
| **Project Title** | AI Multi-Agent Resume Analysis & Job Recommendation System |
| **Institution** | Nepal College of Information Technology (NCIT), Balkumari, Lalitpur |
| **Affiliation** | Pokhara University |
| **Department** | Software Engineering |
| **Degree** | Bachelor of Software Engineering |
| **Supervisor** | Bhushan Thapa, Head of Department, Software Engineering |
| **Report Date** | August 2026 |

</div>

### Author

<div align="center">

<img src="frontend/public/team/harsh2.jpg" width="100" alt="Harsh Chaudhary Kalwar"><br>
**Harsh Chaudhary Kalwar**<br>
AI Engineer & Backend Developer

Designed and implemented the four AI agents, the behavioral trait-scoring and TF-IDF similarity models, LLaMA 3.2 prompt engineering, Ollama deployment and performance benchmarking, and the full evaluation methodology behind the results above.

</div>

Full technical detail — literature review, per-agent algorithm derivations, SDLC breakdown, and the complete evaluation writeup — is summarised above. The [documentations](documentations/) folder has blank Word templates for the [proposal](documentations/MajorProjectProposalReport.docx) and [final report](documentations/MajorProjectFinalReport.docx): same chapter structure, with placeholders and a short guide under each heading, ready for your own final year project.

---

## 📄 License

This project is open source, released under the [MIT License](LICENSE) — © 2026 Harsh Chaudhary. Developed as an academic capstone; free to reuse, modify, and distribute per the license terms.
