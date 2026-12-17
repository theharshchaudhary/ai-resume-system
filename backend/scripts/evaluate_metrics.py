"""
Evaluation harness for the metrics documented in README.md's "Evaluation
Metrics" section.

This is a genuine, small-scale, reproducible evaluation — NOT a synthetic
benchmark. Ground truth for skills and trait-score bands was hand-labeled
by directly reading each resume's raw extracted text, decided BEFORE running
the system (to avoid anchoring bias), and is recorded verbatim below rather
than regenerated at run time, so the labels themselves are auditable.

Sample: 4 real, distinct resumes already present in uploads/ at evaluation
time (two revisions of one candidate's resume, a docx-converted revision of
the same, and one different candidate's resume). This is a worked example of
the methodology, not a statistically powered study — see the caveats printed
at the end of each section.

Run: venv\\Scripts\\python.exe scripts\\evaluate_metrics.py
"""
import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.parser import run_parser_agent
from app.agents.profiler import compute_scores, _score_band
from app.agents.recommendation import compute_job_matches, build_candidate_text, _get_job_index

# ─────────────────────────────────────────────────────────────────────────
# Resume set
# ─────────────────────────────────────────────────────────────────────────

RESUMES = {
    "A_harsh_v1": "uploads/1_cv.pdf",
    "B_harsh_v2": "uploads/1_harshchaudhary_cv.pdf",
    "C_harsh_docx": "uploads/15_Harsh_Chaudhary_CV.docx.pdf",
    "D_pranil": "uploads/1_pranilpodelresume (1).pdf",
}

# ─────────────────────────────────────────────────────────────────────────
# Ground truth — technical skills explicitly listed in each resume's Skills
# section (soft skills like "Leadership"/"Communication" excluded: the
# system's KNOWN_SKILLS vocabulary is deliberately tools/tech-only, so
# grading it against soft skills would be an unfair target, not a real gap).
# Aliases normalize naming variants that are unambiguously the same
# technology (react.js == react, etc.) — applied symmetrically to both
# ground truth and system output before comparison.
# ─────────────────────────────────────────────────────────────────────────

GROUND_TRUTH_SKILLS = {
    "A_harsh_v1": {
        "c", "c++", "python", "javascript", "html", "css", "react.js",
        "tailwind css", "laravel", "php", "mysql", "git", "github", "aws", "canva",
    },
    "B_harsh_v2": {
        "javascript", "html", "css", "react.js", "tailwind css", "laravel",
        "php", "python", "mysql", "git", "github", "canva", "aws",
    },
    "C_harsh_docx": {
        "javascript", "html", "css", "react.js", "tailwind css", "laravel",
        "php", "python", "mysql", "git", "github", "canva", "aws",
    },
    "D_pranil": {
        "react.js", "next.js", "typescript", "tailwind css", "vite", "javascript",
        "node.js", "express.js", "fastapi", "rest api", "mysql", "mongodb",
        "prisma orm", "tinydb", "supabase", "docker", "docker compose", "git",
        "n8n", "postman", "vs code", "figma",
    },
}

ALIASES = {
    "react": "react.js", "next": "next.js", "node": "node.js",
    "vue": "vue.js", "express": "express.js",
}

def normalize(skill: str) -> str:
    s = skill.strip().lower()
    return ALIASES.get(s, s)

# ─────────────────────────────────────────────────────────────────────────
# Ground truth — trait score bands, judged independently from the raw resume
# text BEFORE calling compute_scores(), using the exact band boundaries
# profiler.py's _score_band() uses (minimal <20, low 20-44, moderate 45-74,
# high >=75) so the comparison is apples-to-apples.
#
# A_harsh_v1 is EXCLUDED from this section: its scores were already seen
# repeatedly during tonight's scoring-calibration work, so a "blind" human
# judgment for it would be contaminated by memory of the system's own
# output. Cohen's Kappa here is computed only over B, C, D (15 rated items).
# ─────────────────────────────────────────────────────────────────────────

GROUND_TRUTH_BANDS = {
    "B_harsh_v2": {
        "leadership": "moderate",       # self-directed content creation, 4k+ community, no formal team leadership
        "problem_solving": "high",      # 4 projects, concrete measurable outcomes
        "communication": "high",        # teaches via YouTube tutorials, active community building
        "adaptability": "moderate",     # PHP/Laravel + JS/React — solid but single ecosystem
        "technical_depth": "moderate",  # decent full-stack breadth, no infra/testing/advanced tooling
    },
    "C_harsh_docx": {
        "leadership": "high",           # explicit mentoring of juniors + cross-functional collab + content creation
        "problem_solving": "high",      # real production work experience + 4 projects
        "communication": "high",        # cross-functional collaboration, code reviews, content creation
        "adaptability": "moderate",     # same stack as B, real-world context adds maturity not breadth
        "technical_depth": "high",      # production DB optimization + REST API design work experience
    },
    "D_pranil": {
        "leadership": "high",           # multiple "Lead" titles, coordinated 70+ person workshop, club officer role
        "problem_solving": "high",      # sophisticated projects: OTP auth, real-time APIs, Docker orchestration
        "communication": "high",        # workshop coordination, cross-functional roles
        "adaptability": "high",         # broadest stack of the 4: frontend+backend+db+devops+design
        "technical_depth": "high",      # most technically sophisticated project set of the 4
    },
}

BAND_ORDER = {"minimal": 0, "low": 1, "moderate": 2, "high": 3}

def main():
    print("=" * 78)
    print("PARSING METRICS — Skill Extraction Precision / Recall / F1")
    print("=" * 78)

    parsed_cache = {}
    precisions, recalls, f1s = [], [], []
    for label, path in RESUMES.items():
        parsed = run_parser_agent(path)
        parsed_cache[label] = parsed
        extracted = {normalize(s) for s in parsed.get("skills", []) if s}
        truth = {normalize(s) for s in GROUND_TRUTH_SKILLS[label]}

        tp = extracted & truth
        fp = extracted - truth
        fn = truth - extracted

        precision = len(tp) / len(extracted) if extracted else 0.0
        recall = len(tp) / len(truth) if truth else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        precisions.append(precision); recalls.append(recall); f1s.append(f1)

        print(f"\n{label}:")
        print(f"  ground truth ({len(truth)}): {sorted(truth)}")
        print(f"  extracted    ({len(extracted)}): {sorted(extracted)}")
        print(f"  true positives: {sorted(tp)}")
        print(f"  false positives (extracted, not in ground truth): {sorted(fp)}")
        print(f"  false negatives (in resume, missed by system): {sorted(fn)}")
        print(f"  precision={precision:.3f} recall={recall:.3f} f1={f1:.3f}")

    print(f"\n--- Averaged over {len(RESUMES)} resumes ---")
    print(f"Mean Precision: {sum(precisions)/len(precisions):.3f}")
    print(f"Mean Recall:    {sum(recalls)/len(recalls):.3f}")
    print(f"Mean F1:        {sum(f1s)/len(f1s):.3f}")

    print("\n" + "=" * 78)
    print("TRAIT SCORING — Cohen's Kappa (system band vs. independent judgment)")
    print("=" * 78)

    from sklearn.metrics import cohen_kappa_score
    human_labels, system_labels = [], []
    for label, truth_bands in GROUND_TRUTH_BANDS.items():
        scores = compute_scores(parsed_cache[label])
        print(f"\n{label}:")
        for trait, human_band in truth_bands.items():
            system_score = scores[trait]
            system_band = _score_band(system_score)
            match = "OK" if system_band == human_band else "MISS"
            print(f"  {trait:18s} human={human_band:9s} system={system_band:9s} (score={system_score}) {match}")
            human_labels.append(BAND_ORDER[human_band])
            system_labels.append(BAND_ORDER[system_band])

    kappa = cohen_kappa_score(human_labels, system_labels, weights="linear")
    exact_agreement = sum(1 for h, s in zip(human_labels, system_labels) if h == s) / len(human_labels)
    print(f"\n--- Over {len(human_labels)} rated items (3 resumes x 5 traits; "
          f"A_harsh_v1 excluded — rater had prior knowledge of its scores) ---")
    print(f"Exact band agreement: {exact_agreement:.3f}")
    print(f"Cohen's Kappa (linear-weighted, credits near-misses): {kappa:.3f}")

    print("\n" + "=" * 78)
    print("RECOMMENDATION ENGINE — top-5 matches per resume (for relevance judging)")
    print("=" * 78)
    print("(explanation-generation LLM step skipped — irrelevant to Precision@K/NDCG,")
    print(" this only exercises the actual TF-IDF matching/ranking being evaluated)")

    jobs, vectorizer, job_tfidf = _get_job_index()
    for label in RESUMES:
        scores = compute_scores(parsed_cache[label])
        candidate_text = build_candidate_text(parsed_cache[label])
        recs = compute_job_matches(candidate_text, jobs, vectorizer, job_tfidf,
                                    scores["composite"], parsed_cache[label].get("skills", []))
        print(f"\n{label} (composite={scores['composite']}):")
        for i, r in enumerate(recs, 1):
            print(f"  {i}. [{r['compatibility_percent']}%] {r['title']} @ {r['company']} "
                  f"({r['domain']}) — matched: {r['matched_skills']}")

if __name__ == "__main__":
    main()
