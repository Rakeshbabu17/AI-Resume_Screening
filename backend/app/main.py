from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import hashlib
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct, or_

from typing import List, Optional
from pathlib import Path
import shutil
import uuid
import re

from .database import Base, engine, get_db
from .models import Candidate, Resume, Job, ResumeAnalysis, User
from .auth import router as auth_router, get_current_user

from .resume_parser import extract_resume_text
from .candidate_extractor import extract_candidate_information
from .resume_matcher import (
    calculate_resume_match,
    extract_required_skills
)


app = FastAPI(
    title="AI Resume Screening API",
    version="2.5.0"
)
app.include_router(auth_router)

# CREATE DATABASE TABLES ON APPLICATION STARTUP
@app.on_event("startup")
def create_database_tables():
    Base.metadata.create_all(bind=engine)


# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:5501",
        "http://localhost:5501",
        "https://ai-resumescreening-frontend.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


UPLOAD_DIR = (
    Path(__file__).resolve().parent.parent / "uploads"
)

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


# Job Management request model
class JobPayload(BaseModel):
    job_title: str = Field(..., min_length=1, max_length=150)
    job_description: str = Field(..., min_length=1)


@app.get("/")
def home():
    return {
        "message": "AI Resume Screening API is running",
        "database": "PostgreSQL configured"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy"
    }


# Dashboard statistics
@app.get("/api/dashboard-stats")
def dashboard_stats(db: Session = Depends(get_db)):

    total_resumes = db.query(
        func.count(Resume.resume_id)
    ).scalar() or 0

    total_jobs = db.query(
        func.count(Job.job_id)
    ).scalar() or 0

    shortlisted_candidates = db.query(
        func.count(distinct(ResumeAnalysis.resume_id))
    ).filter(
        ResumeAnalysis.overall_match_percentage >= 70
    ).scalar() or 0

    return {
        "total_resumes": total_resumes,
        "total_jobs": total_jobs,
        "shortlisted": shortlisted_candidates
    }


# ==================================================
# RESUME MANAGEMENT
# ==================================================

# View and search resumes
@app.get("/api/resumes")
def get_all_resumes(
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):

    query = db.query(
        Resume,
        Candidate
    ).outerjoin(
        Candidate,
        Resume.candidate_id == Candidate.candidate_id
    )

    if search and search.strip():

        search_value = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Candidate.full_name.ilike(search_value),
                Candidate.email.ilike(search_value)
            )
        )

    resume_records = query.order_by(
        Resume.uploaded_at.desc()
    ).all()

    resumes = []

    for resume, candidate in resume_records:

        resumes.append({
            "resume_id": resume.resume_id,
            "candidate_id": resume.candidate_id,
            "candidate_name": (
                candidate.full_name if candidate else None
            ),
            "email": (
                candidate.email if candidate else None
            ),
            "phone": (
                candidate.phone if candidate else None
            ),
            "original_filename": resume.original_filename,
            "file_type": resume.file_type,
            "uploaded_at": resume.uploaded_at
        })

    return {
        "total_resumes": len(resumes),
        "search_query": search,
        "resumes": resumes
    }



# Get individual resume details by ID
@app.get("/api/resumes/{resume_id}")
def get_resume_by_id(
    resume_id: int,
    db: Session = Depends(get_db)
):
    resume = db.query(Resume).filter(
        Resume.resume_id == resume_id
    ).first()

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    candidate = db.query(Candidate).filter(
        Candidate.candidate_id == resume.candidate_id
    ).first()

    analyses = db.query(ResumeAnalysis).filter(
        ResumeAnalysis.resume_id == resume_id
    ).all()

    return {
        "resume_id": resume.resume_id,
        "candidate_id": resume.candidate_id,
        "candidate_name": candidate.full_name if candidate else None,
        "email": candidate.email if candidate else None,
        "phone": candidate.phone if candidate else None,
        "filename": resume.original_filename,
        "file_type": resume.file_type,
        "uploaded_at": resume.uploaded_at,
        "analysis_history": [
            {
                "analysis_id": item.analysis_id,
                "job_id": item.job_id,
                "skill_match_percentage": item.skill_match_percentage,
                "text_similarity_percentage": item.text_similarity_percentage,
                "overall_match_percentage": item.overall_match_percentage,
                "matched_skills": item.matched_skills,
                "missing_skills": item.missing_skills,
                "analyzed_at": item.analyzed_at
            }
            for item in analyses
        ]
    }

# Download an uploaded resume
@app.get("/api/resumes/{resume_id}/download")
def download_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    # Find resume in database
    resume = db.query(Resume).filter(
        Resume.resume_id == resume_id
    ).first()

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    # Find the physical file
    file_path = UPLOAD_DIR / resume.stored_filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Resume file not found on server."
        )

    # Return file for download
    return FileResponse(
        path=str(file_path),
        filename=resume.original_filename
    )
# Get all candidates
@app.get("/api/candidates")
def get_all_candidates(
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Candidate)

    # Search by candidate name or email
    if search and search.strip():
        search_value = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Candidate.full_name.ilike(search_value),
                Candidate.email.ilike(search_value)
            )
        )

    candidates = query.order_by(
        Candidate.created_at.desc(),
        Candidate.candidate_id.desc()
    ).all()

    candidate_list = []

    for candidate in candidates:

        resumes = db.query(Resume).filter(
            Resume.candidate_id == candidate.candidate_id
        ).order_by(
            Resume.uploaded_at.desc()
        ).all()

        candidate_list.append({
            "candidate_id": candidate.candidate_id,
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "created_at": candidate.created_at,
            "total_resumes": len(resumes),
            "resumes": [
                {
                    "resume_id": resume.resume_id,
                    "original_filename": resume.original_filename,
                    "file_type": resume.file_type,
                    "uploaded_at": resume.uploaded_at
                }
                for resume in resumes
            ]
        })

    return {
        "total_candidates": len(candidate_list),
        "search_query": search,
        "candidates": candidate_list
    }

# Get resume analysis history
@app.get("/api/analysis-history")
def get_analysis_history(
    db: Session = Depends(get_db)
):
    analysis_records = db.query(
        ResumeAnalysis,
        Resume,
        Candidate,
        Job
    ).join(
        Resume,
        ResumeAnalysis.resume_id == Resume.resume_id
    ).join(
        Candidate,
        Resume.candidate_id == Candidate.candidate_id
    ).join(
        Job,
        ResumeAnalysis.job_id == Job.job_id
    ).order_by(
        ResumeAnalysis.analyzed_at.desc()
    ).all()

    history = []

    for analysis, resume, candidate, job in analysis_records:
        history.append({
            "analysis_id": analysis.analysis_id,
            "resume_id": resume.resume_id,
            "candidate_id": candidate.candidate_id,
            "candidate_name": candidate.full_name,
            "email": candidate.email,
            "filename": resume.original_filename,
            "job_id": job.job_id,
            "job_title": job.job_title,
            "skill_match_percentage": analysis.skill_match_percentage,
            "text_similarity_percentage": analysis.text_similarity_percentage,
            "overall_match_percentage": analysis.overall_match_percentage,
            "matched_skills": analysis.matched_skills,
            "missing_skills": analysis.missing_skills,
            "analyzed_at": analysis.analyzed_at
        })

    return {
        "total_analyses": len(history),
        "analysis_history": history
    }

# Get statistics for a specific job
@app.get("/api/jobs/{job_id}/statistics")
def get_job_statistics(
    job_id: int,
    db: Session = Depends(get_db)
):
    # Check whether the job exists
    job = db.query(Job).filter(
        Job.job_id == job_id
    ).first()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    # Calculate statistics for this job
    statistics = db.query(
        func.count(ResumeAnalysis.analysis_id),
        func.avg(ResumeAnalysis.skill_match_percentage),
        func.avg(ResumeAnalysis.text_similarity_percentage),
        func.avg(ResumeAnalysis.overall_match_percentage),
        func.max(ResumeAnalysis.overall_match_percentage),
        func.min(ResumeAnalysis.overall_match_percentage)
    ).filter(
        ResumeAnalysis.job_id == job_id
    ).one()

    total_analyses = statistics[0] or 0

    return {
        "job_id": job.job_id,
        "job_title": job.job_title,
        "total_analyses": total_analyses,
        "average_skill_match_percentage": (
            round(float(statistics[1]), 2)
            if statistics[1] is not None else 0
        ),
        "average_text_similarity_percentage": (
            round(float(statistics[2]), 2)
            if statistics[2] is not None else 0
        ),
        "average_overall_match_percentage": (
            round(float(statistics[3]), 2)
            if statistics[3] is not None else 0
        ),
        "highest_overall_match_percentage": (
            round(float(statistics[4]), 2)
            if statistics[4] is not None else None
        ),
        "lowest_overall_match_percentage": (
            round(float(statistics[5]), 2)
            if statistics[5] is not None else None
        )
    }
# Delete a resume
@app.delete("/api/resumes/{resume_id}")
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):

    resume = db.query(Resume).filter(
        Resume.resume_id == resume_id
    ).first()

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    candidate_id = resume.candidate_id
    stored_filename = resume.stored_filename

    file_path = (
        UPLOAD_DIR / stored_filename
    ).resolve()

    if file_path.parent != UPLOAD_DIR.resolve():
        raise HTTPException(
            status_code=400,
            detail="Invalid stored resume file path."
        )

    try:

        db.query(ResumeAnalysis).filter(
            ResumeAnalysis.resume_id == resume_id
        ).delete(synchronize_session=False)

        db.delete(resume)
        db.flush()

        if candidate_id is not None:

            remaining_resumes = db.query(
                Resume
            ).filter(
                Resume.candidate_id == candidate_id
            ).count()

            if remaining_resumes == 0:

                candidate = db.query(
                    Candidate
                ).filter(
                    Candidate.candidate_id == candidate_id
                ).first()

                if candidate is not None:
                    db.delete(candidate)

        db.commit()

    except Exception as error:

        db.rollback()

        print(f"Resume deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while deleting the resume."
        )

    file_deleted = True

    try:

        if file_path.is_file():
            file_path.unlink()

    except OSError as error:

        file_deleted = False

        print(f"Resume file deletion error: {error}")

    return {
        "message": "Resume record deleted successfully.",
        "resume_id": resume_id,
        "file_deleted": file_deleted
    }


# ==================================================
# JOB MANAGEMENT
# ==================================================

# 1. View all jobs
@app.get("/api/jobs")
def get_all_jobs(db: Session = Depends(get_db)):

    jobs = db.query(Job).order_by(
        Job.created_at.desc(),
        Job.job_id.desc()
    ).all()

    return {
        "total_jobs": len(jobs),
        "jobs": [
            {
                "job_id": job.job_id,
                "job_title": job.job_title,
                "job_description": job.job_description,
                "created_at": job.created_at
            }
            for job in jobs
        ]
    }


# 2. Create a new job
@app.post("/api/jobs", status_code=201)
def create_job(
    job_data: JobPayload,
    db: Session = Depends(get_db)
):

    job_title = job_data.job_title.strip()
    job_description = job_data.job_description.strip()

    if not job_title or not job_description:
        raise HTTPException(
            status_code=400,
            detail="Job title and job description cannot be empty."
        )

    job = Job(
        job_title=job_title,
        job_description=job_description
    )

    try:

        db.add(job)
        db.commit()
        db.refresh(job)

        return {
            "message": "Job created successfully.",
            "job": {
                "job_id": job.job_id,
                "job_title": job.job_title,
                "job_description": job.job_description,
                "created_at": job.created_at
            }
        }

    except Exception as error:

        db.rollback()

        print(f"Job creation error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while creating a job."
        )


# 3. View one job by ID
@app.get("/api/jobs/{job_id}")
def get_job(
    job_id: int,
    db: Session = Depends(get_db)
):

    job = db.query(Job).filter(
        Job.job_id == job_id
    ).first()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    return {
        "job_id": job.job_id,
        "job_title": job.job_title,
        "job_description": job.job_description,
        "created_at": job.created_at
    }


# 4. Update an existing job
@app.put("/api/jobs/{job_id}")
def update_job(
    job_id: int,
    job_data: JobPayload,
    db: Session = Depends(get_db)
):

    job = db.query(Job).filter(
        Job.job_id == job_id
    ).first()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    job_title = job_data.job_title.strip()
    job_description = job_data.job_description.strip()

    if not job_title or not job_description:
        raise HTTPException(
            status_code=400,
            detail="Job title and job description cannot be empty."
        )

    try:

        job.job_title = job_title
        job.job_description = job_description

        db.commit()
        db.refresh(job)

        return {
            "message": "Job updated successfully.",
            "job": {
                "job_id": job.job_id,
                "job_title": job.job_title,
                "job_description": job.job_description,
                "created_at": job.created_at
            }
        }

    except Exception as error:

        db.rollback()

        print(f"Job update error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while updating the job."
        )


# 5. Delete a job and its related analysis records
@app.delete("/api/jobs/{job_id}")
def delete_job(
    job_id: int,
    db: Session = Depends(get_db)
):

    job = db.query(Job).filter(
        Job.job_id == job_id
    ).first()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    try:

        deleted_analyses = db.query(
            ResumeAnalysis
        ).filter(
            ResumeAnalysis.job_id == job_id
        ).delete(synchronize_session=False)

        db.delete(job)
        db.commit()

        return {
            "message": (
                "Job and its related analysis records "
                "deleted successfully."
            ),
            "job_id": job_id,
            "deleted_analysis_records": deleted_analyses
        }

    except Exception as error:

        db.rollback()

        print(f"Job deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while deleting a job."
        )


# ==================================================
# RESUME UPLOAD
# ==================================================


@app.post("/api/upload-resumes")
async def upload_resumes(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    uploaded_files = []
    saved_paths = []
    skipped_files = []

    try:

        for file in files:

            if not file.filename:
                raise HTTPException(
                    status_code=400,
                    detail="A file has no filename."
                )

            extension = Path(file.filename).suffix.lower()

            if extension not in ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file format: {file.filename}"
                )

        for file in files:

            extension = Path(file.filename).suffix.lower()

            # Read file contents and calculate SHA-256 hash.
            file_content = await file.read()
            content_hash = hashlib.sha256(file_content).hexdigest()

            # Check whether identical file already exists.
            existing_resume = db.query(Resume).filter(
                Resume.content_hash == content_hash
            ).first()

            if existing_resume:
                skipped_files.append({
                    "filename": file.filename,
                    "status": "duplicate",
                    "message": "This resume has already been uploaded."
                })
                continue

            saved_filename = (
                f"{uuid.uuid4().hex}{extension}"
            )

            file_path = UPLOAD_DIR / saved_filename

            with file_path.open("wb") as buffer:
                buffer.write(file_content)

            saved_paths.append(file_path)

            extracted_text = extract_resume_text(file_path)

            candidate_info = extract_candidate_information(
                extracted_text
            )

            candidate = Candidate(
                full_name=candidate_info.get("candidate_name"),
                email=candidate_info.get("email"),
                phone=candidate_info.get("phone")
            )

            db.add(candidate)
            db.flush()

            resume = Resume(
                candidate_id=candidate.candidate_id,
                original_filename=file.filename,
                stored_filename=saved_filename,
                file_type=extension.replace(".", ""),
                content_hash=content_hash
            )

            db.add(resume)
            db.flush()

            uploaded_files.append({
                "file_id": saved_filename,
                "resume_id": resume.resume_id,
                "candidate_id": candidate.candidate_id,
                "original_filename": file.filename,
                "status": "uploaded",
                "candidate_information": candidate_info
            })

        db.commit()

        return {
            "message": "Resume upload process completed.",
            "total_files": len(uploaded_files),
            "files": uploaded_files,
            "skipped_files": skipped_files,
            "total_skipped": len(skipped_files)
        }

    except Exception as error:

        db.rollback()

        for file_path in saved_paths:
            if file_path.exists():
                file_path.unlink()

        if isinstance(error, HTTPException):
            raise error

        print(f"Upload error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while uploading resumes."
        )

    finally:

        for file in files:
            await file.close()



# ==================================================
# RESUME ANALYSIS
# ==================================================

@app.post("/api/analyze-resumes")
async def analyze_resumes(
    job_description: str = Form(...),
    file_ids: List[str] = Form(...),
    job_title: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    if not job_description.strip():
        raise HTTPException(
            status_code=400,
            detail="Job description cannot be empty."
        )

    if not file_ids:
        raise HTTPException(
            status_code=400,
            detail="Please upload resumes before analysis."
        )

    required_skills = extract_required_skills(
        job_description
    )

    if not required_skills:
        raise HTTPException(
            status_code=400,
            detail=(
                "No supported technical skills were detected "
                "in the job description. Please add relevant "
                "skills such as Python, SQL, AWS or Power BI."
            )
        )

    file_ids = list(dict.fromkeys(file_ids))

    selected_resumes = []

    for file_id in file_ids:

        if not re.fullmatch(
            r"[0-9a-f]{32}\.(pdf|docx)",
            file_id
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid resume file ID."
            )

        resume = db.query(Resume).filter(
            Resume.stored_filename == file_id
        ).first()

        if resume is None:
            raise HTTPException(
                status_code=404,
                detail=f"Resume record not found: {file_id}"
            )

        file_path = UPLOAD_DIR / file_id

        if not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"Uploaded resume file not found: {file_id}"
            )

        selected_resumes.append(
            (resume, file_path)
        )

    results = []

    try:

        job = Job(
            job_title=(
                job_title.strip()
                if job_title and job_title.strip()
                else "Untitled Job"
            ),
            job_description=job_description.strip()
        )

        db.add(job)
        db.flush()

        for resume, file_path in selected_resumes:

            resume_text = extract_resume_text(file_path)

            if not resume_text.strip():
                continue

            candidate = db.query(Candidate).filter(
                Candidate.candidate_id == resume.candidate_id
            ).first()

            if candidate is None:
                continue

            candidate_info = extract_candidate_information(
                resume_text
            )

            match_result = calculate_resume_match(
                resume_text,
                candidate_info.get("skills", []),
                job_description
            )

            if match_result["status"] != "success":
                continue

            analysis = ResumeAnalysis(
                resume_id=resume.resume_id,
                job_id=job.job_id,
                skill_match_percentage=(
                    match_result["skill_match_percentage"]
                ),
                text_similarity_percentage=(
                    match_result["text_similarity_percentage"]
                ),
                overall_match_percentage=(
                    match_result["overall_match_percentage"]
                ),
                matched_skills=(
                    match_result["matched_skills"]
                ),
                missing_skills=(
                    match_result["missing_skills"]
                )
            )

            db.add(analysis)

            results.append({
                "file_id": resume.stored_filename,
                "original_filename": resume.original_filename,
                "candidate_name": candidate.full_name,
                "email": candidate.email,
                "overall_match_percentage":
                    match_result["overall_match_percentage"],
                "skill_match_percentage":
                    match_result["skill_match_percentage"],
                "text_similarity_percentage":
                    match_result["text_similarity_percentage"],
                "matched_skills":
                    match_result["matched_skills"],
                "missing_skills":
                    match_result["missing_skills"],
                "required_skills":
                    match_result["required_skills"]
            })

        db.commit()

        results.sort(
            key=lambda candidate:
                candidate["overall_match_percentage"],
            reverse=True
        )

        return {
            "message": "Resume analysis completed and saved.",
            "job_id": job.job_id,
            "total_candidates": len(results),
            "results": results
        }

    except Exception as error:

        db.rollback()

        print(f"Analysis error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while analyzing resumes."
        )