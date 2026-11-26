
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .skills import SKILL_ALIASES


def extract_required_skills(job_description):
    found_skills = []
    text = job_description.lower()

    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias.lower())
                + r"(?!\w)"
            )

            if re.search(pattern, text):
                found_skills.append(skill)
                break

    return found_skills


def calculate_skill_match(candidate_skills, required_skills):
    candidate_set = {
        skill.lower() for skill in candidate_skills
    }

    matched_skills = [
        skill for skill in required_skills
        if skill.lower() in candidate_set
    ]

    missing_skills = [
        skill for skill in required_skills
        if skill.lower() not in candidate_set
    ]

    if not required_skills:
        skill_score = 0.0
    else:
        skill_score = (
            len(matched_skills) / len(required_skills)
        ) * 100

    return {
        "skill_score": round(skill_score, 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }


def calculate_text_similarity(resume_text, job_description):
    if not resume_text.strip() or not job_description.strip():
        return 0.0

    documents = [resume_text, job_description]

    vectorizer = TfidfVectorizer(
        stop_words="english"
    )

    try:
        vectors = vectorizer.fit_transform(documents)

        similarity = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0]

        return round(float(similarity * 100), 2)

    except ValueError:
        return 0.0


def calculate_resume_match(
    resume_text,
    candidate_skills,
    job_description
):
    required_skills = extract_required_skills(
        job_description
    )

    if not required_skills:
        return {
            "status": "insufficient_job_description",
            "message": (
                "No supported technical skills were detected. "
                "Please add relevant technical skills to the "
                "job description."
            ),
            "required_skills": [],
            "matched_skills": [],
            "missing_skills": [],
            "skill_match_percentage": None,
            "text_similarity_percentage": None,
            "overall_match_percentage": None
        }

    skill_result = calculate_skill_match(
        candidate_skills,
        required_skills
    )

    text_score = calculate_text_similarity(
        resume_text,
        job_description
    )

    overall_score = (
        skill_result["skill_score"] * 0.70
        + text_score * 0.30
    )

    return {
        "status": "success",
        "message": "Resume matching completed.",
        "required_skills": required_skills,
        "matched_skills": skill_result["matched_skills"],
        "missing_skills": skill_result["missing_skills"],
        "skill_match_percentage": skill_result["skill_score"],
        "text_similarity_percentage": text_score,
        "overall_match_percentage": round(
            overall_score, 2
        )
    }
