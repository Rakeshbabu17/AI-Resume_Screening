
import pytest

from app.candidate_extractor import extract_skills
from app.resume_matcher import extract_required_skills


def test_python_alias():
    assert "Python" in extract_skills(
        "Experienced in Python programming"
    )


def test_power_bi_alias():
    assert "Power BI" in extract_skills(
        "Created dashboards using PowerBI"
    )


def test_postgresql_alias():
    assert "PostgreSQL" in extract_skills(
        "Worked with PostgreSQL and MySQL"
    )


def test_react_alias():
    assert "React" in extract_skills(
        "Frontend development using React.js"
    )


def test_devops_skills():
    skills = extract_skills(
        "Experience with Docker, Kubernetes, Jenkins and Terraform"
    )

    assert "Docker" in skills
    assert "Kubernetes" in skills
    assert "Jenkins" in skills
    assert "Terraform" in skills


def test_ai_skills():
    skills = extract_skills(
        "Experience in Machine Learning, NLP and Generative AI"
    )

    assert "Machine Learning" in skills
    assert "Natural Language Processing" in skills
    assert "Generative AI" in skills


def test_github_does_not_match_git():
    skills = extract_skills(
        "Used GitHub for source code management"
    )

    assert "GitHub" in skills
    assert "Git" not in skills


def test_skill_case_insensitive():
    skills = extract_skills(
        "PYTHON, SQL, POWER BI and TABLEAU"
    )

    assert "Python" in skills
    assert "SQL" in skills
    assert "Power BI" in skills
    assert "Tableau" in skills


def test_no_skills_found():
    assert extract_skills(
        "Good communication and teamwork"
    ) == []


def test_required_skills_from_job_description():
    job_description = """
    Required Skills:
    Python
    SQL
    Power BI
    Tableau

    Responsibilities:
    Create dashboards and analyze data.
    """

    skills = extract_required_skills(job_description)

    assert "Python" in skills
    assert "SQL" in skills
    assert "Power BI" in skills
    assert "Tableau" in skills


def test_preferred_skills_not_required():
    job_description = """
    Required Skills:
    Python
    SQL

    Preferred Skills:
    AWS
    Docker
    """

    skills = extract_required_skills(job_description)

    assert "Python" in skills
    assert "SQL" in skills

    assert "AWS" not in skills
    assert "Docker" not in skills


def test_no_duplicate_skills():
    skills = extract_skills(
        "Python programming, Python, and Python development"
    )

    assert skills.count("Python") == 1


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
