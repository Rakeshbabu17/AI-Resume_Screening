
# AI Resume Screening System

An AI-powered resume screening application that helps recruiters analyze resumes, identify relevant skills, and rank candidates based on job requirements.

## Project Overview

The AI Resume Screening System allows users to upload multiple resumes in PDF and DOCX formats and compare them against a given job description.

The system extracts resume information, identifies relevant skills, calculates matching scores, and displays ranked candidate results.

## Key Features

- Upload multiple PDF and DOCX resumes.
- Drag-and-drop resume upload.
- Extract candidate information from resumes.
- Identify required and matched skills.
- Calculate skill matching percentage.
- Calculate text similarity percentage.
- Generate an overall matching score.
- Identify missing skills.
- Rank candidates based on matching scores.
- Display dashboard statistics.
- Store candidate and analysis information in PostgreSQL.

## Technologies Used

### Frontend
- HTML5
- CSS3
- JavaScript
- Bootstrap 5

### Backend
- Python
- FastAPI
- Uvicorn

### Database
- PostgreSQL
- SQLAlchemy
- Psycopg2

### Resume Processing and Analysis
- PyMuPDF
- python-docx
- Scikit-learn
- TF-IDF and Cosine Similarity

## Project Structure

```text
AI Resume Screening/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── skills.py
│   │   ├── resume_parser.py
│   │   ├── candidate_extractor.py
│   │   └── resume_matcher.py
│   │
│   ├── tests/
│   │   ├── test_database.py
│   │   └── test_resume_matcher.py
│   │
│   ├── uploads/
│   │   └── .gitkeep
│   │
│   ├── .env
│   └── requirements.txt
│
├── frontend/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── index.html
│
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Download the Project

Download or clone the project folder to your computer.

### 2. Create a Python Virtual Environment

Open the backend folder in the terminal and run:

```bash
python -m venv .venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Database

Install PostgreSQL and create a database named:

```text
ai_resume_screening
```

Configure your database credentials in the backend `.env` file:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_resume_screening
DB_USER=postgres
DB_PASSWORD=your_local_database_password
```

Replace the password with your local PostgreSQL password.

### 6. Start the Backend

From the backend directory, run:

```bash
python -m uvicorn app.main:app --reload --reload-dir app
```

Backend URL:

http://127.0.0.1:8000

API Documentation:

http://127.0.0.1:8000/docs

### 7. Start the Frontend

Open `frontend/index.html` using VS Code Live Server.

## Resume Matching Process

The application uses the following scoring approach:

- Skill Match: 70%
- Text Similarity: 30%

Overall Match Score:

```text
Overall Score =
(Skill Match × 0.70) +
(Text Similarity × 0.30)
```

Candidates are ranked according to their overall matching scores.

A score of 70% or higher is used as the current shortlist threshold.

## Running Tests

Run the following commands from the backend directory.

Resume matching tests:

```bash
python -m tests.test_resume_matcher
```

Database test:

```bash
python -m tests.test_database
```

## Security Notes

- Do not share the `.env` file.
- Do not upload real candidate resumes to public repositories.
- Keep database credentials private.
- The uploads folder is used for storing uploaded resumes.

## Project Status

The application currently supports resume uploading, information extraction, skill matching, candidate ranking, and dashboard statistics.

---

**Project:** AI Resume Screening System  
**Purpose:** Automated Resume Analysis and Candidate Matching
