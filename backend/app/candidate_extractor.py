
import re
from .skills import SKILL_ALIASES


def extract_email(text):
    match = re.search(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        text
    )
    return match.group(0) if match else None


def extract_phone(text):
    match = re.search(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        text
    )
    return match.group(0) if match else None


def extract_name(text):
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return None

    first_line = lines[0]

    if "@" in first_line or re.search(r"\d{6,}", first_line):
        return None

    if len(first_line.split()) <= 5 and len(first_line) <= 60:
        return first_line

    return None


def extract_skills(text):
    found_skills = []
    text_lower = text.lower()

    for skill, aliases in SKILL_ALIASES.items():
        for alias in aliases:

            pattern = (
                r"(?<!\w)"
                + re.escape(alias.lower())
                + r"(?!\w)"
            )

            if re.search(pattern, text_lower):
                found_skills.append(skill)
                break

    return found_skills


def extract_education(text):
    education_keywords = [
        "B.Tech", "B.E", "B.Sc", "B.Com",
        "BBA", "BCA", "M.Tech", "M.E",
        "M.Sc", "MBA", "MCA", "Ph.D",
        "Bachelor", "Master", "Diploma"
    ]

    found_education = []

    for qualification in education_keywords:
        if re.search(
            re.escape(qualification),
            text,
            re.IGNORECASE
        ):
            found_education.append(qualification)

    return list(dict.fromkeys(found_education))


def extract_experience(text):
    patterns = re.findall(
        r"\b\d+(?:\.\d+)?\+?\s*(?:years?|yrs?|months?)\b",
        text,
        re.IGNORECASE
    )

    return list(dict.fromkeys(patterns))


def extract_candidate_information(text):
    return {
        "candidate_name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience_keywords": extract_experience(text)
    }
