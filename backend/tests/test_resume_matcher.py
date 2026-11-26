
import sys
from pathlib import Path

# Add the backend folder to Python's import path
backend_dir = Path(__file__).resolve().parent.parent

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Import the resume matching function
from app.resume_matcher import calculate_resume_match


# Test 1: Normal resume matching
print("\n========== NORMAL MATCHING TEST ==========")

resume_text = """
Python developer with SQL knowledge.
Experience with Power BI, Tableau and Excel.
Knowledge of Machine Learning and Data Analysis.
"""

candidate_skills = [
    "Python",
    "SQL",
    "Power BI",
    "Tableau",
    "Excel",
    "Machine Learning",
    "Data Analysis"
]

job_description = """
We need a Data Analyst with Python, SQL, Power BI,
Tableau, Excel, Machine Learning, Data Analysis and AWS.
"""

result = calculate_resume_match(
    resume_text,
    candidate_skills,
    job_description
)

print("Status:", result["status"])
print("Required Skills:", result["required_skills"])
print("Matched Skills:", result["matched_skills"])
print("Missing Skills:", result["missing_skills"])
print("Skill Match:", result["skill_match_percentage"], "%")
print("Text Similarity:", result["text_similarity_percentage"], "%")
print("Overall Match:", result["overall_match_percentage"], "%")

assert result["status"] == "success"
assert "AWS" in result["missing_skills"]
assert result["overall_match_percentage"] is not None

print("Normal matching test passed.")


# Test 2: Job description without supported skills
print("\n========== NO SKILLS VALIDATION TEST ==========")

result_without_skills = calculate_resume_match(
    "Candidate has general office experience.",
    [],
    "We need a motivated and responsible employee."
)

print("Status:", result_without_skills["status"])
print("Message:", result_without_skills["message"])
print("Overall Match:", result_without_skills["overall_match_percentage"])

assert (
    result_without_skills["status"]
    == "insufficient_job_description"
)

assert result_without_skills["overall_match_percentage"] is None

print("No skills validation test passed.")

print("\nAll matching tests completed successfully.")
