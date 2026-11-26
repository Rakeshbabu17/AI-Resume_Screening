
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .skills import SKILL_ALIASES


REQUIRED_SECTION_HEADINGS = {
    "required skills",
    "technical skills",
    "must have skills",
    "must-have skills",
    "mandatory skills",
    "required technical skills",
}

RESPONSIBILITY_SECTION_HEADINGS = {
    "responsibilities",
    "job responsibilities",
    "key responsibilities",
    "roles and responsibilities",
    "role and responsibilities",
    "what you will do",
    "what you'll do",
}

PREFERRED_SECTION_HEADINGS = {
    "preferred skills",
    "preferable skills",
    "good to have skills",
    "nice to have skills",
    "optional skills",
    "preferred qualifications",
}

OTHER_SECTION_HEADINGS = {
    "qualifications",
    "about the role",
    "about the job",
    "job description",
    "requirements",
    "experience",
    "education",
    "what we offer",
    "benefits",
    "preferred experience",
}


def normalize_heading(line):
    line = line.strip()
    line = re.sub(r"^#+\s*", "", line)
    line = re.sub(r"^\*+", "", line)
    line = re.sub(r"\*+$", "", line)
    line = re.sub(r"^[-•]\s*", "", line)
    line = line.strip().rstrip(":").strip()

    return line.lower()


def extract_job_sections(job_description):
    """
    Extract required skills and responsibilities separately.
    Also retain a fallback description excluding preferred sections.
    """

    lines = job_description.splitlines()

    required_lines = []
    responsibility_lines = []
    fallback_lines = []

    current_section = "other"

    required_found = False
    responsibility_found = False

    for line in lines:
        heading = normalize_heading(line)

        if heading in REQUIRED_SECTION_HEADINGS:
            current_section = "required"
            required_found = True
            continue

        if heading in RESPONSIBILITY_SECTION_HEADINGS:
            current_section = "responsibilities"
            responsibility_found = True
            continue

        if heading in PREFERRED_SECTION_HEADINGS:
            current_section = "excluded"
            continue

        if heading in OTHER_SECTION_HEADINGS:
            current_section = "other"
            continue

        if current_section == "required":
            required_lines.append(line)

        elif current_section == "responsibilities":
            responsibility_lines.append(line)

        if current_section != "excluded":
            fallback_lines.append(line)

    return {
        "required_text": "\n".join(required_lines),
        "responsibility_text": "\n".join(responsibility_lines),
        "fallback_text": "\n".join(fallback_lines),
        "required_found": required_found,
        "responsibility_found": responsibility_found,
    }


def extract_required_skills(job_description):
    sections = extract_job_sections(job_description)

    if sections["required_found"]:
        skill_text = sections["required_text"]
    else:
        skill_text = sections["fallback_text"]

    skill_text = skill_text.lower()

    found_skills = []

    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:
            pattern = (
                r"(?<!\w)"
                + re.escape(alias.lower())
                + r"(?!\w)"
            )

            if re.search(pattern, skill_text):
                found_skills.append(skill)
                break

    return found_skills


def extract_relevant_job_text(job_description):
    """
    Build text for similarity scoring using required skills
    and responsibilities, excluding preferred sections.
    """

    sections = extract_job_sections(job_description)

    relevant_parts = []

    if sections["required_text"].strip():
        relevant_parts.append(sections["required_text"])

    if sections["responsibility_text"].strip():
        relevant_parts.append(sections["responsibility_text"])

    if relevant_parts:
        return "\n".join(relevant_parts)

    return sections["fallback_text"]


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
    relevant_job_text = extract_relevant_job_text(
        job_description
    )

    if not resume_text.strip() or not relevant_job_text.strip():
        return 0.0

    documents = [
        resume_text,
        relevant_job_text
    ]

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
