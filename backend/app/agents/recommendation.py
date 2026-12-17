import json
import os
import time
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.llm import LLMUnavailable, chat as llm_chat
from app.utils.logger import log_agent, log_error
from app.constants import (
    LLM_MAX_RETRIES, LLM_RETRY_DELAY, OLLAMA_MODEL, OLLAMA_BASE_URL,
    RECOMMENDATION_ALPHA, RECOMMENDATION_BETA, TOP_K_RECOMMENDATIONS
)


# ─── LLM Retry Logic ─────────────────────────────────────────────────────────

def call_llm_with_retry(messages: list) -> str:
    """Ask the configured AI (see app/llm.py). Raises LLMUnavailable."""
    return llm_chat(messages, tag="Recommendation")

# ─── Load Job Corpus ──────────────────────────────────────────────────────────

def load_job_corpus() -> list:
    corpus_path = os.path.join(os.path.dirname(__file__), "..", "data", "jobs.json")
    with open(corpus_path, "r", encoding="utf-8") as f:
        return json.load(f)

# The job corpus is static (a bundled jobs.json), so re-reading the file and
# re-fitting a TfidfVectorizer over all ~300 job documents on every single
# /resume/recommend request was pure waste — only the candidate's own vector
# actually changes per request. Fit once, reuse; each request now only calls
# vectorizer.transform() on the candidate text.
_job_corpus_cache: list | None = None
_vectorizer_cache: TfidfVectorizer | None = None
_job_tfidf_cache = None

def _get_job_index():
    global _job_corpus_cache, _vectorizer_cache, _job_tfidf_cache
    if _job_corpus_cache is None:
        jobs = load_job_corpus()
        job_texts = [job["title"] + " " + job["description"] for job in jobs]
        vectorizer = TfidfVectorizer(stop_words="english")
        job_tfidf = vectorizer.fit_transform(job_texts)
        _job_corpus_cache, _vectorizer_cache, _job_tfidf_cache = jobs, vectorizer, job_tfidf
    return _job_corpus_cache, _vectorizer_cache, _job_tfidf_cache

# ─── Build Candidate Text ─────────────────────────────────────────────────────

def build_candidate_text(parsed_data: dict) -> str:
    parts = []
    parts.append(" ".join(parsed_data.get("skills", [])))
    for exp in parsed_data.get("experience", []):
        parts.append(exp.get("title", ""))
        parts.append(exp.get("description", ""))
    for proj in parsed_data.get("projects", []):
        parts.append(proj.get("name", ""))
        parts.append(proj.get("description", ""))
        parts.append(" ".join(proj.get("technologies", [])))
    for cert in parsed_data.get("certifications", []):
        parts.append(cert.get("name", ""))
    return " ".join([p for p in parts if p])

# ─── TF-IDF Matching ─────────────────────────────────────────────────────────

def compute_job_matches(candidate_text: str, jobs: list, vectorizer: TfidfVectorizer, job_tfidf,
                         composite_score: float, candidate_skills: list) -> list:
    candidate_vector = vectorizer.transform([candidate_text])
    feature_names = vectorizer.get_feature_names_out()
    candidate_terms = set(candidate_vector.nonzero()[1])
    skills_lower = {s.lower() for s in candidate_skills}

    results = []
    for i, job in enumerate(jobs):
        job_vector = job_tfidf[i]
        sim = cosine_similarity(candidate_vector, job_vector)[0][0]
        # Scale raw TF-IDF similarity (typically 0.1-0.3) to a more meaningful range
        # TF-IDF on short skill texts rarely exceeds 0.35 — scale to 0-1 range
        scaled_sim = min(sim / 0.35, 1.0)
        final_score = (RECOMMENDATION_ALPHA * scaled_sim) + (RECOMMENDATION_BETA * (composite_score / 100))
        compatibility = round(min(final_score * 100, 99), 1)

        # Vocabulary terms present in both the candidate text and this job's
        # title+description — i.e. exactly what's driving the cosine similarity —
        # ranked by their combined TF-IDF weight, real skills preferred over
        # incidental keyword overlap.
        shared_indices = candidate_terms & set(job_vector.nonzero()[1])
        ranked = sorted(shared_indices, key=lambda idx: candidate_vector[0, idx] * job_vector[0, idx], reverse=True)
        shared_terms = [feature_names[idx] for idx in ranked]
        skill_matches = [t for t in shared_terms if t.lower() in skills_lower]
        other_matches = [t for t in shared_terms if t.lower() not in skills_lower]

        # TF-IDF's default tokenizer splits on punctuation and drops single
        # letters, so multi-word skills ("Machine Learning") and symbol
        # skills ("C++", "C#") never appear whole in `shared_terms` even when
        # genuinely present in the job text. A direct substring check against
        # the verbatim skill string catches what tokenization silently drops.
        job_text_lower = (job["title"] + " " + job["description"]).lower()
        already_matched_lower = {t.lower() for t in shared_terms}
        direct_matches = [
            s for s in candidate_skills
            if s and s.lower() not in already_matched_lower and s.lower() in job_text_lower
        ]

        matched_skills = (skill_matches + direct_matches + other_matches)[:6]

        results.append({
            "job_id": job["id"],
            "title": job["title"],
            "company": job["company"],
            "location": job["location"],
            "domain": job["domain"],
            "similarity_score": round(float(sim), 4),
            "compatibility_percent": compatibility,
            "matched_skills": matched_skills
        })

    results.sort(key=lambda x: x["compatibility_percent"], reverse=True)
    return results[:TOP_K_RECOMMENDATIONS]

# ─── Match Explanation ────────────────────────────────────────────────────────

def generate_match_explanation(job: dict, parsed_data: dict, similarity_score: float, compatibility_percent: float, matched_skills: list) -> str:
    # When there's no real keyword overlap, the old prompt still handed the
    # LLM a "matched skills" list (silently backfilled from the candidate's
    # generic skills) and told it to claim two of them as matches — a direct
    # hallucination for weakly-relevant jobs. Be honest about the gap instead.
    if matched_skills:
        skills_context = ", ".join(matched_skills)
        instruction = "Be specific and encouraging, and name at least two of the matched skills/keywords below."
    else:
        skills_context = ", ".join(parsed_data.get("skills", [])[:6]) or "their listed background"
        instruction = (
            "No strong keyword overlap was found between the resume and this job description. "
            "Do not claim any of the skills below were matched requirements for this job — instead, "
            "honestly note the limited overlap and mention at most one way the candidate's background "
            "could still transfer."
        )
    prompt = f"""
In 2 sentences, explain why this candidate might be a good fit for this job.
{instruction}
Skills/keywords: {skills_context}
Compatibility score: {compatibility_percent}% (raw similarity {similarity_score})
Job: {job['title']} at {job['company']}
Job description excerpt: {job.get('description', '')[:300]}
Return only 2 sentences, no bullet points:
"""
    return call_llm_with_retry([{"role": "user", "content": prompt}])

def _fallback_explanation(compatibility_percent: float, matched_skills: list) -> str:
    """Pure template fallback if the LLM is down — mirrors the profiler's
    narrative fallback so a single Ollama hiccup can't discard already-
    computed TF-IDF matches for all recommendations."""
    if matched_skills:
        return (
            f"This role shares {compatibility_percent}% estimated compatibility, "
            f"driven largely by overlap in {', '.join(matched_skills[:3])}."
        )
    return (
        f"This role shows {compatibility_percent}% estimated compatibility based on overall resume "
        f"strength, though limited keyword overlap was detected — worth reviewing the full description."
    )

# ─── Main Agent Runner ────────────────────────────────────────────────────────

def run_recommendation_agent(parsed_data: dict, composite_score: float) -> list:
    log_agent("Recommendation", "Loading job corpus...")
    jobs, vectorizer, job_tfidf = _get_job_index()
    log_agent("Recommendation", f"Loaded {len(jobs)} jobs")
    log_agent("Recommendation", "Building candidate profile...")
    candidate_text = build_candidate_text(parsed_data)
    log_agent("Recommendation", "Computing TF-IDF matches...")
    matches = compute_job_matches(candidate_text, jobs, vectorizer, job_tfidf, composite_score, parsed_data.get("skills", []))
    log_agent("Recommendation", "Generating match explanations...")
    for match in matches:
        job = next(j for j in jobs if j["id"] == match["job_id"])
        try:
            match["explanation"] = generate_match_explanation(
                job, parsed_data, match["similarity_score"], match["compatibility_percent"], match["matched_skills"]
            )
        except Exception as e:
            # One failed LLM call used to discard every already-computed
            # match for the whole request. Fall back per-job instead.
            log_error(f"[Recommendation] Explanation LLM failed for job {job['id']} — using fallback", e)
            match["explanation"] = _fallback_explanation(match["compatibility_percent"], match["matched_skills"])
    log_agent("Recommendation", f"Top {len(matches)} matches found!")
    return matches