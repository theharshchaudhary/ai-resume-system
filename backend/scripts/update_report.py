# -*- coding: utf-8 -*-
"""
Updates MajorProjectFinalReport.docx with the n=57 expanded evaluation
findings. Only safe operations are used: paragraph run-text replacement
(preserving a bold label run where one exists) and table.add_row() /
cell-text edits — no column insertion, no element deletion, no structural
reshuffling that could corrupt the document.
"""
import docx
import copy

PATH = r"c:\Users\harsh\OneDrive\Documents\GitHub\ai-resume-system\documentations\MajorProjectFinalReport.docx"

doc = docx.Document(PATH)
paras = doc.paragraphs
tables = doc.tables


def replace_para_text(para, new_text, bold_label=None):
    """Replace a paragraph's visible text. If bold_label is given and the
    paragraph's first run is bold, keep that run as the label (unchanged)
    and put new_text in a single following run, preserving the second
    run's original formatting as a base. Otherwise collapse to one run."""
    runs = para.runs
    if bold_label and runs and runs[0].bold and runs[0].text.strip().startswith(bold_label.split(":")[0]):
        # keep label run, rewrite the rest
        base_font = runs[1].font if len(runs) > 1 else runs[0].font
        for r in runs[1:]:
            r.text = ""
        if len(runs) > 1:
            runs[1].text = new_text
        else:
            new_run = para.add_run(new_text)
            new_run.bold = False
    else:
        base = runs[0] if runs else para.add_run("")
        base.text = new_text
        for r in runs[1:]:
            r.text = ""


def set_cell(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    run.bold = bold


# ── Abstract (para 43) ──────────────────────────────────────────────────
replace_para_text(paras[43],
    "Critically, every component of the system runs on locally hosted infrastructure - LLaMA 3.2 served "
    "through Ollama - with no reliance on external APIs. The web interface is built in React.js with a "
    "FastAPI backend and MariaDB database. An initial evaluation against four hand-labeled software-"
    "engineering resumes suggested strong performance (F1 = 0.95 for parsing, Precision@5/NDCG@5 = 1.00 "
    "for recommendations), but following panel feedback that this sample was too small to be conclusive, "
    "the evaluation was expanded to 57 domain-diverse resumes (39 real, hand-collected candidates across "
    "eight professional domains plus 18 disclosed AI-generated resumes supplementing thin domains). At "
    "this scale a more honest picture emerged: resume-parsing F1 fell to 0.51, trait-scoring agreement "
    "with human judgment (Cohen's Kappa) remained low at 0.12, and recommendation Precision@5/NDCG@5 "
    "settled at 0.42/0.60, all short of their proposed targets - traced primarily to the Parser Agent's "
    "rule-based extraction not generalizing from clean, single-column software-engineer resumes to the "
    "more varied formatting of real-world, cross-domain CVs. Targeted fixes recovered roughly 46% of the "
    "parsing gap without closing it; this finding, its root-cause diagnosis, and the fixes applied are "
    "documented transparently in Section 12."
)

# ── 12.1 Evaluation Methodology (para 500) ──────────────────────────────
replace_para_text(paras[500],
    "Ground truth for skill lists was hand-transcribed by directly reading each resume's raw text, "
    "decided before running the system where practical, to avoid the labeler's judgment being anchored "
    "by the system's own output. The initial evaluation sample comprised four real, distinct resumes "
    "present in the project's own upload history. Following supervisory panel feedback that n=4 was too "
    "small to be conclusive, the evaluation was expanded to n=57: 39 real, hand-collected resumes "
    "spanning eight professional domains (software/IT, HR, finance/banking, sales/marketing, "
    "hospitality/tourism, civil engineering, development sector/NGO, and general administration/"
    "operations), gathered from consenting personal contacts, plus 18 disclosed, AI-generated synthetic "
    "resumes used to supplement coverage in domains where real samples remained thin (hospitality, "
    "banking, civil engineering, development sector) - a data source the supervising panel confirmed was "
    "acceptable provided it is clearly disclosed and never presented as real, which it is throughout this "
    "report and in the underlying evaluation script.\n\n"
    "Several of the 63 raw source files collected for the real-resume batch proved to be page fragments "
    "of the same person's resume, split across files by the collection process; every such group was "
    "identified and merged (constituent files' extracted text concatenated in the correct order) before "
    "evaluation, so no individual is double-counted and the system is graded against the complete resume "
    "a user would actually upload. Eight further raw files were excluded outright: four extracted no "
    "text at all (scanned/image-only PDFs, outside the system's stated text-layer-only scope per Section "
    "4.2), one was a Nepali-language government exam admit card and one a bank securities registration "
    "form (neither is a resume), and two were orphaned boilerplate fragments with no attributable "
    "identity.\n\n"
    "Skill ground truth for the expanded sample was transcribed directly from each resume's own skills-"
    "equivalent content (an explicit skills-type section, or - where none exists, common on prose-heavy "
    "non-technical CVs - genuinely stated hard/tool skills evidenced anywhere in the resume text), "
    "excluding soft skills throughout. Trait-band ground truth (minimal/low/moderate/high per trait, used "
    "for the Cohen's Kappa measurement in Section 12.3) for the expanded n=57 sample is an AI-assisted "
    "first-pass judgment, applying the same qualitative rubric and band definitions used for the original "
    "human-judged n=15 pilot, and is reported as such: it is a provisional measurement, not a substitute "
    "for the independent human judgment the Kappa metric is intended to compare against, and human "
    "verification of these bands is listed as a concrete next step in Section 14. The expanded evaluation "
    "is fully reproducible via backend/scripts/evaluate_metrics_expanded.py."
)

# ── 12.2 ground truth line (para 502) ───────────────────────────────────
replace_para_text(paras[502],
    "the technical (hard/tool) skills genuinely stated in each resume - sourced from an explicit "
    "skills-type section where present, and otherwise (common on prose-heavy, non-technical resumes) "
    "from clearly-stated skill evidence elsewhere in the resume text. Soft skills are excluded "
    "throughout, since the system's skill vocabulary is deliberately tools/technology/domain-hard-"
    "skill-only.",
    bold_label="Ground truth:"
)

# ── 12.2 defects paragraph (para 504) — expand with new findings ───────
replace_para_text(paras[504],
    "This evaluation directly found and fixed real parser defects. The original n=4 pilot surfaced two: "
    "(1) a wrapped sentence fragment coincidentally matching a section-header keyword and silently "
    "truncating the actual section being read mid-sentence; and (2) single-letter entries in the "
    "controlled skill vocabulary (\u201cC\u201d, \u201cR\u201d) matching almost any text at all under the "
    "original substring check. The subsequent n=57 expansion surfaced four more, all now fixed and "
    "covered by the reproducible evaluation script: (3) the skills-section detector only recognized the "
    "literal headers \u201cSkills\u201d/\u201cTechnical Skills\u201d/\u201cTechnologies\u201d/\u201cTools\u201d, "
    "missing common real-world variants such as \u201cCore Competencies\u201d, singular \u201cSKILL\u201d, and "
    "\u201cTechnical Proficiencies\u201d, causing entire skills sections to be silently missed regardless of "
    "vocabulary coverage; (4) the controlled skill vocabulary and its companion full-document whitelist "
    "scan were both scoped entirely to software/IT terms, so non-technical resumes (finance, HR, "
    "hospitality, banking, civil engineering) had structurally no path to a nonzero skill match - both "
    "were extended with equivalent domain-specific hard-skill vocabulary; and (5) the experience-entry "
    "parser's title/company detection rejected any line longer than eight words and required specific "
    "date-format patterns, so dense, single-line, multi-role entries common on senior candidates' resumes "
    "(e.g. \u201cHulas Group \u2014 Group HR Head (Infra, Iron, Khadya, Prime Steel) 2025 Sept \u2013 Till "
    "Date\u201d) were silently dropped in their entirety, including their bullet content - fixed with "
    "dedicated combined-line handling and expanded date-pattern recognition (including \u201cTill "
    "Date\u201d and year-before-month ordering)."
)

# ── para 505 (blank spacer) — improvement trajectory ────────────────────
replace_para_text(paras[505],
    "Together, these fixes moved n=57 Resume Parsing F1 from 0.347 (immediately after expansion, before "
    "any fixes) to 0.508 (final) - a 46% relative improvement - though still short of the 0.85 target. "
    "The residual gap is concentrated in resumes using non-standard, prose-heavy, or heavily multi-"
    "column/graphic layouts that the rule-based section-detection approach was not designed for; "
    "splitting the final sample by source confirms this: real, hand-collected resumes average F1 = "
    "0.498, versus F1 = 0.532 for the clean, single-column, AI-generated synthetic resumes, indicating "
    "formatting diversity - not vocabulary coverage - is now the dominant bottleneck."
)

# ── 12.3 Kappa ground truth (para 507) ──────────────────────────────────
replace_para_text(paras[507],
    "an independent trait-band judgment (minimal/low/moderate/high) made from each resume's raw text "
    "before running the scorer. The original pilot measurement used 15 rated items (3 resumes \u00d7 5 "
    "traits, human-judged). Following the n=57 expansion, trait-band ground truth was drafted as an "
    "AI-assisted first pass (using the same qualitative rubric and band definitions as the original "
    "human-judged pilot) across all 57 resumes \u00d7 5 traits = 285 rated items - a scale increase "
    "intended to address panel feedback on sample size, but reported with an explicit and important "
    "caveat: this ground truth has not yet been independently verified by a human rater, and the Kappa "
    "figures below should be read as provisional pending that verification (see Section 14), since the "
    "metric's entire purpose is to measure agreement with genuine human judgment.",
    bold_label="Ground truth:"
)

# ── 12.3 findings (para 509) ────────────────────────────────────────────
replace_para_text(paras[509],
    "This is the one proposed target the system does not meet at either sample size, and it is reported "
    "plainly rather than reframed to look better. At n=15 (original pilot), two genuine defects were "
    "found and fixed: a scoring non-determinism bug (Profiler Agent scoring from LLM-rewritten, non-"
    "reproducible text - fixed by scoring from the stable, rule-extracted text instead) and narrow "
    "Leadership/Communication lexicons missing noun/title/gerund forms. These moved Kappa from 0.010 to "
    "0.198 at n=15. At n=57 (285 rated items - large enough that the result is no longer dominated by "
    "small-sample noise the way the n=15 figure was), Kappa measured 0.094 before further fixes and "
    "0.123 after the parser fixes described in Section 12.2, plus a targeted fix to the experience-entry "
    "parser's title/company detection specifically to recover richer bullet text for senior, multi-role "
    "candidates. The root cause identified at this scale is different from - and upstream of - the "
    "original \u201ckeyword lexicon ceiling\u201d diagnosis: the Profiler Agent scores from text assembled "
    "from the Parser Agent's already-extracted experience and project descriptions (Section 6.1.2), so "
    "when the Parser fails to correctly extract a candidate's experience bullets (the same formatting-"
    "generalization gap documented in Section 12.2), the Profiler never sees the leadership/achievement "
    "language at all, regardless of lexicon quality. Senior HR/business candidates with dense, multi-"
    "role resumes (e.g. a 12-year HR Director scoring \u201cminimal\u201d leadership despite an unambiguous "
    "title and team-management history) illustrate this concretely. Lemmatization of the trait lexicons, "
    "identified in the original report as the fix for this gap, would not on its own resolve it; closing "
    "the gap requires more robust experience-section extraction first, identified as the primary "
    "direction for future work in Section 14."
)

# ── 12.4 recommendation relevance (para 512) ────────────────────────────
replace_para_text(paras[512],
    "For the expanded n=57 evaluation, relevance was judged by domain-set membership: a recommended job "
    "counts as relevant if its job-corpus domain falls within a mapped set of plausible domains for the "
    "candidate's professional background (e.g. a Finance/Banking candidate's relevant set includes "
    "Finance, Banking, Fintech, and Risk Management job-corpus domains) - a reproducible, disclosed proxy "
    "consistent in spirit with the original n=4 methodology's skill-overlap judging, chosen because "
    "manually judging relevance for 57\u00d75 = 285 individual recommendations was not feasible within the "
    "evaluation timeline. Under this measure, Precision@5 averaged 0.421 and NDCG@5 averaged 0.601 "
    "across all 57 profiles (0.400 for the 39 real resumes alone, 0.467 for the 18 synthetic), a "
    "substantial drop from the original n=4 result of a perfect 1.00/1.00. That original result is now "
    "understood to have been an artifact of testing exclusively against software-engineering resumes "
    "matched against a job corpus in which Software Development was already the single largest category "
    "- the easiest possible case, not a representative one. The n=57 figures, while lower, are the more "
    "credible measurement of real recommendation quality across the system's intended domain range."
)

# ── Conclusion (para 527, 528) ───────────────────────────────────────────
replace_para_text(paras[527],
    "Evaluated first against a small n=4 hand-labeled pilot sample, the system appeared to exceed its "
    "resume-parsing accuracy target (F1 = 0.951) and its recommendation-relevance target (Precision@5 "
    "and NDCG@5 both 1.00), while falling short of its trait-scoring consistency target (Cohen's Kappa "
    "= 0.198 against a > 0.70 target). Prompted by supervisory panel feedback that n=4 was not a "
    "statistically credible sample, the evaluation was expanded to 57 resumes spanning eight "
    "professional domains (39 real, hand-collected candidates plus 18 disclosed synthetic resumes "
    "filling thin domains). This more rigorous evaluation told a substantially different story: resume-"
    "parsing F1 fell to 0.508, Cohen's Kappa remained low at 0.123, and Precision@5/NDCG@5 settled at "
    "0.421/0.601 - none of the three original targets held up at scale. Root-cause analysis, conducted "
    "with the same evidence-first rigor as the original evaluation, traced the shortfall primarily to "
    "the Parser Agent's rule-based section- and experience-entry detection failing to generalize from "
    "the clean, single-column, software-engineer-style resumes it was implicitly tuned on to the far "
    "more varied real-world formatting of cross-domain resumes - a deeper and more consequential finding "
    "than the original report's \u201ckeyword lexicon ceiling\u201d diagnosis, which itself turned out to be "
    "a downstream symptom of this same upstream extraction gap. Six concrete defects were found and "
    "fixed across both evaluation rounds - two in the original n=4 pilot and four more at n=57, "
    "including a bug that silently dropped entire multi-role job entries (and their bullet content) for "
    "senior candidates - recovering roughly 46% of the parsing gap (F1 0.347\u21920.508) without closing "
    "it. The project's real contribution is, again, not only the built system but the evaluation "
    "methodology itself: applied at increasing rigor and scale, it surfaced defects and a "
    "generalization gap that a smaller or less adversarial validation pass would have missed entirely, "
    "and that the original n=4 result had actively obscured."
)
replace_para_text(paras[528],
    "Overall, the project demonstrates that a fully local, API-free multi-agent LLM pipeline is "
    "practically viable on commodity hardware for structured resume analysis and job recommendation in "
    "the Nepali context for its primary tested domain (software engineering), but that generalizing the "
    "current rule-based extraction approach to the full range of Nepali professional resumes remains "
    "real, unfinished work - transparently documented here, together with a working diagnosis of its "
    "root cause, rather than minimized or left for a future team to rediscover."
)

# ── Further Works (para 532, 536) ────────────────────────────────────────
replace_para_text(paras[532],
    "\u2022  Robustify the Parser Agent's experience-entry and section-boundary detection to handle the "
    "long tail of real-world resume formatting (title-first vs. company-first ordering, keyword-less job "
    "titles, dense single-line multi-role entries, non-standard section headers) - identified in Section "
    "12.3 as the upstream root cause limiting Cohen's Kappa, and a higher-leverage fix than lemmatizing "
    "the trait lexicons alone (evidence in Section 12.3 shows lexicon coverage was not the binding "
    "constraint once extraction was fixed)."
)
replace_para_text(paras[536],
    "\u2022  Independent human verification of the n=57 trait-band ground truth used for the Cohen's "
    "Kappa measurement in Section 12.3, which is currently an AI-assisted first-pass judgment pending "
    "review (Section 12.1) - the most important open item before the n=57 Kappa figure can be reported "
    "as a fully validated measurement. Continued collection of real (non-synthetic) resumes across the "
    "currently-thin domains (civil engineering, development sector, banking) to reduce reliance on the "
    "18 disclosed synthetic profiles in future evaluation rounds is a related, lower-priority extension."
)

# ═════════════════════════════════════════════════════════════════════════
# TABLES
# ═════════════════════════════════════════════════════════════════════════

# Table idx 9 (doc Table 10) — Resume Parsing Accuracy
t = tables[9]
set_cell(t.rows[1].cells[0], "Precision (n=4 pilot)")
set_cell(t.rows[2].cells[0], "Recall (n=4 pilot)")
set_cell(t.rows[3].cells[0], "F1-score (n=4 pilot)")
r = t.add_row()
set_cell(r.cells[0], "Precision (n=57)"); set_cell(r.cells[1], "-"); set_cell(r.cells[2], "0.611")
r = t.add_row()
set_cell(r.cells[0], "Recall (n=57)"); set_cell(r.cells[1], "-"); set_cell(r.cells[2], "0.548")
r = t.add_row()
set_cell(r.cells[0], "F1-score (n=57)"); set_cell(r.cells[1], "> 0.85"); set_cell(r.cells[2], "0.508 (not met)")

# Table idx 10 (doc Table 11) — Trait-scoring consistency
t = tables[10]
set_cell(t.rows[1].cells[0], "Exact band agreement (n=15 pilot)")
set_cell(t.rows[2].cells[0], "Cohen's Kappa, linear-weighted (n=15 pilot)")
r = t.add_row()
set_cell(r.cells[0], "Exact band agreement (n=57, 285 items)")
set_cell(r.cells[1], "0.253"); set_cell(r.cells[2], "0.277"); set_cell(r.cells[3], "-")
r = t.add_row()
set_cell(r.cells[0], "Cohen's Kappa, linear-weighted (n=57, 285 items) \u2014 AI-drafted ground truth, pending human verification")
set_cell(r.cells[1], "0.094"); set_cell(r.cells[2], "0.123"); set_cell(r.cells[3], "> 0.70")

# Table idx 11 (doc Table 12) — Precision@K and NDCG@K
t = tables[11]
set_cell(t.rows[0].cells[1], "Achieved")
set_cell(t.rows[1].cells[0], "Precision@5 (n=4 pilot)")
set_cell(t.rows[2].cells[0], "NDCG@5 (n=4 pilot)")
r = t.add_row()
set_cell(r.cells[0], "Precision@5 (n=57, domain-membership relevance)"); set_cell(r.cells[1], "0.421")
r = t.add_row()
set_cell(r.cells[0], "Precision@5 (n=39 real only)"); set_cell(r.cells[1], "0.400")
r = t.add_row()
set_cell(r.cells[0], "NDCG@5 (n=57)"); set_cell(r.cells[1], "0.601")

# Table idx 14 (doc Table 15) — Summary vs Proposed Targets
t = tables[14]
set_cell(t.rows[1].cells[0], "Resume Parsing F1 (n=4 pilot)")
set_cell(t.rows[2].cells[0], "Trait Scoring Cohen's Kappa (n=4 pilot / n=15 items)")
set_cell(t.rows[3].cells[0], "Recommendation Precision@5/NDCG@5 (n=4 pilot)")
r = t.add_row()
set_cell(r.cells[0], "Resume Parsing F1 (n=57 expanded)")
set_cell(r.cells[1], "> 0.85"); set_cell(r.cells[2], "0.508")
set_cell(r.cells[3], "Not met - root-caused to formatting-generalization gap; 46% relative improvement achieved via targeted fixes (Section 12.2)")
r = t.add_row()
set_cell(r.cells[0], "Trait Scoring Cohen's Kappa (n=57, 285 items)")
set_cell(r.cells[1], "> 0.70"); set_cell(r.cells[2], "0.123")
set_cell(r.cells[3], "Not met - ground truth is AI-drafted pending human verification (Section 14); root-caused to upstream experience-extraction gap")
r = t.add_row()
set_cell(r.cells[0], "Recommendation Precision@5/NDCG@5 (n=57)")
set_cell(r.cells[1], "Qualitative"); set_cell(r.cells[2], "0.421 / 0.601")
set_cell(r.cells[3], "Below n=4 pilot; that result is now understood as an artifact of testing only software-engineering resumes against a software-heavy job corpus")

doc.save(PATH)
print("Saved successfully.")
