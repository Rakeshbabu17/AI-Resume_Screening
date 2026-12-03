
import pytest

from app.resume_matcher import calculate_resume_match


JOB_DESCRIPTION = """
Job Description

Required Skills:
Python, SQL, Power BI, Tableau

Responsibilities:
- Develop data analysis reports.
- Create dashboards using Power BI and Tableau.
- Write SQL queries.
- Use Python for data processing.

Preferred Skills:
AWS, Docker
"""


def test_full_skill_match():
    resume_text = """
    Python developer with SQL experience.
    Skilled in Power BI and Tableau.
    Experienced in data analysis and dashboard development.
    """

    result = calculate_resume_match(
        resume_text,
        ["Python", "SQL", "Power BI", "Tableau"],
        JOB_DESCRIPTION
    )

    assert result["status"] == "success"
    assert result["skill_match_percentage"] == 100.0
    assert len(result["matched_skills"]) == 4
    assert result["missing_skills"] == []
    assert result["overall_match_percentage"] >= 70.0


def test_partial_skill_match():
    resume_text = """
    Python developer with SQL experience.
    Experienced in data processing and reporting.
    """

    result = calculate_resume_match(
        resume_text,
        ["Python", "SQL"],
        JOB_DESCRIPTION
    )

    assert result["status"] == "success"
    assert result["skill_match_percentage"] == 50.0
    assert len(result["matched_skills"]) == 2
    assert len(result["missing_skills"]) == 2


def test_no_matching_skills():
    resume_text = """
    Experienced in customer service,
    communication, administration and sales.
    """

    result = calculate_resume_match(
        resume_text,
        [],
        JOB_DESCRIPTION
    )

    assert result["status"] == "success"
    assert result["skill_match_percentage"] == 0.0
    assert result["matched_skills"] == []
    assert len(result["missing_skills"]) == 4
    assert result["overall_match_percentage"] <= 30.0


def test_preferred_skills_do_not_count_as_required():
    resume_text = """
    Experienced in AWS cloud services and Docker containers.
    """

    result = calculate_resume_match(
        resume_text,
        ["AWS", "Docker"],
        JOB_DESCRIPTION
    )

    assert result["status"] == "success"
    assert result["skill_match_percentage"] == 0.0
    assert result["matched_skills"] == []
    assert "AWS" not in result["required_skills"]
    assert "Docker" not in result["required_skills"]


def test_overall_score_uses_correct_weights():
    resume_text = """
    Python developer with SQL experience.
    Experienced in data analysis and reporting.
    """

    result = calculate_resume_match(
        resume_text,
        ["Python", "SQL"],
        JOB_DESCRIPTION
    )

    expected_score = round(
        result["skill_match_percentage"] * 0.70
        + result["text_similarity_percentage"] * 0.30,
        2
    )

    assert result["overall_match_percentage"] == expected_score
