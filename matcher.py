import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# ============================================
# COMMON SKILL KEYWORDS DATABASE
# Used for explainable keyword matching
# ============================================
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#",
    "sql", "nosql", "mongodb", "postgresql", "mysql",
    "react", "angular", "vue", "node.js", "django", "flask",
    "machine learning", "deep learning", "nlp", "computer vision",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
    "aws", "azure", "gcp", "docker", "kubernetes", "ci/cd",
    "git", "github", "agile", "scrum", "jira",
    "data analysis", "data visualization", "tableau", "power bi",
    "excel", "communication", "leadership", "project management",
    "rest api", "graphql", "microservices", "html", "css",
    "linux", "bash", "testing", "automation", "selenium"
]


def extract_keywords(text, skill_list=None):
    """
    Find which known skills appear in a piece of text.
    Returns a set of matched skills (lowercase).
    """
    if skill_list is None:
        skill_list = COMMON_SKILLS

    text_lower = text.lower()
    found = set()

    for skill in skill_list:
        # word-boundary aware match so 'java' doesn't match 'javascript'
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)

    return found


def keyword_match_score(resume_text, jd_text):
    """
    Compare skills mentioned in resume vs job description.
    Returns score (0-100) and the matched/missing skill lists.
    """
    jd_skills = extract_keywords(jd_text)
    resume_skills = extract_keywords(resume_text)

    if not jd_skills:
        return 0, [], []

    matched = jd_skills & resume_skills
    missing = jd_skills - resume_skills

    score = (len(matched) / len(jd_skills)) * 100

    return round(score, 1), sorted(matched), sorted(missing)


def tfidf_similarity_score(resume_text, jd_text):
    """
    Compute TF-IDF cosine similarity between resume and JD.
    Returns score 0-100.
    """
    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2)
    )

    try:
        tfidf_matrix = vectorizer.fit_transform(
            [jd_text, resume_text]
        )
        similarity = cosine_similarity(
            tfidf_matrix[0:1], tfidf_matrix[1:2]
        )[0][0]
        return round(similarity * 100, 1)
    except ValueError:
        # happens if text is empty after stopword removal
        return 0.0


def extract_years_experience(text):
    """
    Try to find years of experience mentioned in resume.
    Looks for patterns like '5 years', '3+ years experience'
    """
    matches = re.findall(
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*experience",
        text.lower()
    )
    if matches:
        return max(int(m) for m in matches)
    return 0


def calculate_final_score(
    resume_text,
    jd_text,
    tfidf_weight=0.5,
    keyword_weight=0.5
):
    """
    Combine TF-IDF similarity + keyword matching into
    one final score (0-100), plus a breakdown for the UI.
    """
    tfidf_score = tfidf_similarity_score(resume_text, jd_text)
    keyword_score, matched_skills, missing_skills = \
        keyword_match_score(resume_text, jd_text)

    final_score = (
        tfidf_score * tfidf_weight +
        keyword_score * keyword_weight
    )

    years_exp = extract_years_experience(resume_text)

    # Verdict bucket for quick scanning
    if final_score >= 70:
        verdict = "Strong Match"
    elif final_score >= 45:
        verdict = "Moderate Match"
    else:
        verdict = "Weak Match"

    return {
        "final_score": round(final_score, 1),
        "tfidf_score": tfidf_score,
        "keyword_score": keyword_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "years_experience": years_exp,
        "verdict": verdict
    }


def rank_resumes(resumes, jd_text):
    """
    Score and rank a list of resumes against a job description.

    resumes: list of dicts like
        {"name": ..., "filename": ..., "text": ..., "email": ..., "phone": ...}

    Returns the same list, each with scoring added,
    sorted highest score first.
    """
    results = []

    for resume in resumes:
        scoring = calculate_final_score(
            resume["text"], jd_text
        )
        results.append({**resume, **scoring})

    results.sort(key=lambda r: r["final_score"], reverse=True)

    # Add rank position
    for i, r in enumerate(results, start=1):
        r["rank"] = i

    return results
