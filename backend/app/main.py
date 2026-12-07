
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
import uuid
import re

from .database import Base, engine, get_db
from .models import (
    Candidate,
    Resume,
    Job,
    ResumeAnalysis,
    User,
    ScreeningSession,
    ScreeningSessionResume
)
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


@app.on_event("startup")
def create_database_tables():
    Base.metadata.create_all(bind=engine)


# ==================================================
# CORS CONFIGURATION
# ==================================================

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
    allow_headers=["*"]
)


# ==================================================
# CONFIGURATION
# ==================================================

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


# ==================================================
# REQUEST MODELS
# ==================================================

class JobPayload(BaseModel):
    session_id: str
    job_title: str
    job_description: str


class CandidateUpdatePayload(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/")
def root():
    return {
        "message": "AI Resume Screening API is running."
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Backend is running."
    }


# ==================================================
# DASHBOARD STATISTICS
# ==================================================

@app.get("/api/dashboard-stats")
def dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_ids = get_user_resume_ids(current_user, db)

    if not resume_ids:
        return {
            "total_resumes": 0,
            "total_jobs": 0,
            "shortlisted_candidates": 0
        }

    total_resumes = len(resume_ids)

    user_job_ids = [
        row[0]
        for row in db.query(
            ScreeningSession.job_id
        ).filter(
            ScreeningSession.user_id == current_user.user_id,
            ScreeningSession.job_id.isnot(None)
        ).distinct().all()
    ]

    total_jobs = len(user_job_ids)

    shortlisted_candidates = db.query(
        func.count(distinct(ResumeAnalysis.resume_id))
    ).join(
        ScreeningSessionResume,
        ScreeningSessionResume.resume_id == ResumeAnalysis.resume_id
    ).join(
        ScreeningSession,
        ScreeningSession.session_id == ScreeningSessionResume.session_id
    ).filter(
        ScreeningSession.user_id == current_user.user_id,
        ScreeningSession.job_id == ResumeAnalysis.job_id,
        ResumeAnalysis.overall_match_percentage >= 70
    ).scalar() or 0

    return {
        "total_resumes": total_resumes,
        "total_jobs": total_jobs,
        "shortlisted_candidates": shortlisted_candidates
    }


# ==================================================
# RESUME LIST
# ==================================================

@app.get("/api/resumes")
def get_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_ids = get_user_resume_ids(current_user, db)

    if not resume_ids:
        return []

    resumes = db.query(Resume).filter(
        Resume.resume_id.in_(resume_ids)
    ).order_by(
        Resume.uploaded_at.desc()
    ).all()

    results = []

    for resume in resumes:
        candidate = db.query(Candidate).filter(
            Candidate.candidate_id == resume.candidate_id
        ).first()

        results.append({
            "resume_id": resume.resume_id,
            "candidate_id": resume.candidate_id,
            "original_filename": resume.original_filename,
            "stored_filename": resume.stored_filename,
            "file_type": resume.file_type,
            "uploaded_at": resume.uploaded_at,
            "candidate_name": candidate.full_name if candidate else None,
            "email": candidate.email if candidate else None,
            "phone": candidate.phone if candidate else None
        })

    return results


# ==================================================
# CANDIDATE LIST
# ==================================================

@app.get("/api/candidates")
def get_candidates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_ids = get_user_resume_ids(current_user, db)

    if not resume_ids:
        return []

    candidates = db.query(Candidate).join(
        Resume,
        Candidate.candidate_id == Resume.candidate_id
    ).filter(
        Resume.resume_id.in_(resume_ids)
    ).distinct().order_by(
        Candidate.created_at.desc()
    ).all()

    results = []

    for candidate in candidates:
        resumes = db.query(Resume).filter(
            Resume.candidate_id == candidate.candidate_id,
            Resume.resume_id.in_(resume_ids)
        ).all()

        latest_analysis = None

        for resume in resumes:
            analysis = db.query(ResumeAnalysis).join(
                ScreeningSessionResume,
                ScreeningSessionResume.resume_id == ResumeAnalysis.resume_id
            ).join(
                ScreeningSession,
                ScreeningSession.session_id == ScreeningSessionResume.session_id
            ).filter(
                ResumeAnalysis.resume_id == resume.resume_id,
                ScreeningSession.user_id == current_user.user_id,
                ScreeningSession.job_id == ResumeAnalysis.job_id
            ).order_by(
                ResumeAnalysis.analyzed_at.desc(),
                ResumeAnalysis.analysis_id.desc()
            ).first()

            if analysis and (
                latest_analysis is None
                or analysis.analyzed_at > latest_analysis.analyzed_at
                or (
                    analysis.analyzed_at == latest_analysis.analyzed_at
                    and analysis.analysis_id > latest_analysis.analysis_id
                )
            ):
                latest_analysis = analysis

        overall_match = (
            float(latest_analysis.overall_match_percentage)
            if latest_analysis else None
        )

        skill_match = (
            float(latest_analysis.skill_match_percentage)
            if latest_analysis else None
        )

        text_similarity = (
            float(latest_analysis.text_similarity_percentage)
            if latest_analysis else None
        )

        status = (
            "Not analyzed"
            if overall_match is None
            else "Shortlisted"
            if overall_match >= 70
            else "Not shortlisted"
        )

        results.append({
            "candidate_id": candidate.candidate_id,
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "created_at": candidate.created_at,
            "total_resumes": len(resumes),
            "overall_match_percentage": overall_match,
            "skill_match_percentage": skill_match,
            "text_similarity_percentage": text_similarity,
            "status": status,
            "latest_analysis_at": (
                latest_analysis.analyzed_at
                if latest_analysis else None
            )
        })

    return results


# ==================================================
# CANDIDATE DETAILS
# ==================================================

@app.get("/api/candidates/{candidate_id}")
def get_candidate_details(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get only resumes belonging to the logged-in user
    resume_ids = get_user_resume_ids(current_user, db)

    if not resume_ids:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )

    # Confirm that this candidate has a resume owned by this user
    resumes = db.query(Resume).filter(
        Resume.candidate_id == candidate_id,
        Resume.resume_id.in_(resume_ids)
    ).order_by(
        Resume.uploaded_at.desc()
    ).all()

    if not resumes:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )

    candidate = db.query(Candidate).filter(
        Candidate.candidate_id == candidate_id
    ).first()

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )


    resume_results = []

    for resume in resumes:
        analyses = db.query(ResumeAnalysis).join(
            ScreeningSessionResume,
            ScreeningSessionResume.resume_id == ResumeAnalysis.resume_id
        ).join(
            ScreeningSession,
            ScreeningSession.session_id == ScreeningSessionResume.session_id
        ).filter(
            ResumeAnalysis.resume_id == resume.resume_id,
            ScreeningSession.user_id == current_user.user_id,
            ScreeningSession.job_id == ResumeAnalysis.job_id
        ).order_by(
            ResumeAnalysis.analyzed_at.desc(),
            ResumeAnalysis.analysis_id.desc()
        ).all()

        analysis_results = []

        for analysis in analyses:
            job = db.query(Job).filter(
                Job.job_id == analysis.job_id
            ).first()

            analysis_results.append({
                "analysis_id": analysis.analysis_id,
                "job_id": analysis.job_id,
                "job_title": job.job_title if job else None,
                "skill_match_percentage": analysis.skill_match_percentage,
                "text_similarity_percentage": analysis.text_similarity_percentage,
                "overall_match_percentage": analysis.overall_match_percentage,
                "matched_skills": analysis.matched_skills,
                "missing_skills": analysis.missing_skills,
                "analyzed_at": analysis.analyzed_at
            })

        resume_results.append({
            "resume_id": resume.resume_id,
            "original_filename": resume.original_filename,
            "stored_filename": resume.stored_filename,
            "file_type": resume.file_type,
            "uploaded_at": resume.uploaded_at,
            "analyses": analysis_results
        })

    return {
        "candidate_id": candidate.candidate_id,
        "full_name": candidate.full_name,
        "email": candidate.email,
        "phone": candidate.phone,
        "created_at": candidate.created_at,
        "total_resumes": len(resume_results),
        "resumes": resume_results
    }


# ==================================================
# UPDATE CANDIDATE
# ==================================================

@app.put("/api/candidates/{candidate_id}")
def update_candidate(
    candidate_id: int,
    candidate_data: CandidateUpdatePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    resume_ids = get_user_resume_ids(current_user, db)

    if not resume_ids:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )

    # Verify candidate ownership before allowing an update
    owned_resume = db.query(Resume).filter(
        Resume.candidate_id == candidate_id,
        Resume.resume_id.in_(resume_ids)
    ).first()

    if owned_resume is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )
    # Prevent modifying a candidate record shared with another account
    shared_resume = db.query(Resume.resume_id).join(
        ScreeningSessionResume,
        ScreeningSessionResume.resume_id == Resume.resume_id
    ).join(
        ScreeningSession,
        ScreeningSession.session_id == ScreeningSessionResume.session_id
    ).filter(
        Resume.candidate_id == candidate_id,
        ScreeningSession.user_id != current_user.user_id
    ).first()

    if shared_resume:
        raise HTTPException(
            status_code=409,
            detail="This candidate record is shared with another account and cannot be modified."
        )

    candidate = db.query(Candidate).filter(
        Candidate.candidate_id == candidate_id
    ).first()

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate not found."
        )

    update_data = candidate_data.dict(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="Please provide at least one field to update."
        )

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise HTTPException(
                    status_code=400,
                    detail=f"{field} cannot be empty."
                )

        setattr(candidate, field, value)

    try:
        db.commit()
        db.refresh(candidate)

        return {
            "message": "Candidate updated successfully.",
            "candidate": {
                "candidate_id": candidate.candidate_id,
                "full_name": candidate.full_name,
                "email": candidate.email,
                "phone": candidate.phone,
                "created_at": candidate.created_at
            }
        }

    except Exception as error:
        db.rollback()
        print(f"Candidate update error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while updating the candidate."
        )

# ==================================================
# DELETE CANDIDATE
# ==================================================

@app.delete("/api/candidates/{candidate_id}")
def delete_candidate(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Get screening sessions belonging to the logged-in user
        user_session_ids = [
            row[0]
            for row in db.query(
                ScreeningSession.session_id
            ).filter(
                ScreeningSession.user_id == current_user.user_id
            ).all()
        ]

        if not user_session_ids:
            raise HTTPException(
                status_code=404,
                detail="Candidate not found in your account."
            )

        # Find this candidate's resumes linked to the user's sessions
        owned_resume_ids = [
            row[0]
            for row in db.query(
                ScreeningSessionResume.resume_id
            ).join(
                Resume,
                Resume.resume_id == ScreeningSessionResume.resume_id
            ).filter(
                Resume.candidate_id == candidate_id,
                ScreeningSessionResume.session_id.in_(user_session_ids)
            ).distinct().all()
        ]

        if not owned_resume_ids:
            raise HTTPException(
                status_code=404,
                detail="Candidate not found in your account."
            )

        # Remove only this user's links to the candidate's resumes
        db.query(ScreeningSessionResume).filter(
            ScreeningSessionResume.session_id.in_(user_session_ids),
            ScreeningSessionResume.resume_id.in_(owned_resume_ids)
        ).delete(synchronize_session=False)

        deleted_files = []

        # Delete a resume only if no other screening session references it
        for resume_id in owned_resume_ids:
            remaining_link = db.query(
                ScreeningSessionResume
            ).filter(
                ScreeningSessionResume.resume_id == resume_id
            ).first()

            if remaining_link is None:
                resume = db.query(Resume).filter(
                    Resume.resume_id == resume_id
                ).first()

                if resume:
                    deleted_files.append(resume.stored_filename)

                    db.query(ResumeAnalysis).filter(
                        ResumeAnalysis.resume_id == resume_id
                    ).delete(synchronize_session=False)

                    db.delete(resume)

        db.flush()

        # Delete the candidate only if no resumes remain
        remaining_resume = db.query(Resume).filter(
            Resume.candidate_id == candidate_id
        ).first()

        if remaining_resume is None:
            candidate = db.query(Candidate).filter(
                Candidate.candidate_id == candidate_id
            ).first()

            if candidate:
                db.delete(candidate)

        db.commit()

        # Remove files from disk only after the database transaction succeeds
        deleted_file_count = 0

        for stored_filename in deleted_files:
            file_path = UPLOAD_DIR / stored_filename

            try:
                if file_path.is_file():
                    file_path.unlink()
                    deleted_file_count += 1
            except OSError as file_error:
                print(
                    f"Resume file cleanup error for "
                    f"{stored_filename}: {file_error}"
                )

        return {
            "message": "Candidate deleted from your account successfully.",
            "candidate_id": candidate_id,
            "deleted_resume_records": len(deleted_files),
            "deleted_resume_files": deleted_file_count
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()
        print(f"Candidate deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while deleting the candidate."
        )


# ==================================================
# ANALYSIS HISTORY
# ==================================================

@app.get("/api/analysis-history")
def get_analysis_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Return one history record per non-empty screening session
    belonging to the currently logged-in user.
    """

    sessions = db.query(ScreeningSession).filter(
        ScreeningSession.user_id == current_user.user_id
    ).order_by(
        ScreeningSession.created_at.desc()
    ).all()

    results = []

    for screening_session in sessions:

        mappings = db.query(ScreeningSessionResume).filter(
            ScreeningSessionResume.session_id ==
            screening_session.session_id
        ).all()

        if not mappings:
            continue

        resume_ids = list({
            mapping.resume_id for mapping in mappings
        })

        total_resumes = len(resume_ids)

        job = None

        if screening_session.job_id is not None:
            job = db.query(Job).filter(
                Job.job_id == screening_session.job_id
            ).first()

        analyses = []

        if job and resume_ids:
            analyses = db.query(ResumeAnalysis).join(
                ScreeningSessionResume,
                ScreeningSessionResume.resume_id == ResumeAnalysis.resume_id
            ).join(
                ScreeningSession,
                ScreeningSession.session_id == ScreeningSessionResume.session_id
            ).filter(
                ResumeAnalysis.job_id == job.job_id,
                ResumeAnalysis.resume_id.in_(resume_ids)
            ).filter(
                ScreeningSession.session_id == screening_session.session_id,
                ScreeningSession.user_id == current_user.user_id
            ).order_by(
                ResumeAnalysis.analyzed_at.desc(),
                ResumeAnalysis.analysis_id.desc()
            ).all()

        analyzed_resume_ids = {
            analysis.resume_id for analysis in analyses
        }

        analyzed_count = len(analyzed_resume_ids)

        if analyzed_count == 0:
            status = "Uploaded"
            history_date = screening_session.created_at

        elif analyzed_count >= total_resumes:
            status = "Completed"
            history_date = analyses[0].analyzed_at

        else:
            status = "Partially analyzed"
            history_date = analyses[0].analyzed_at

        results.append({
            "session_id": screening_session.session_id,
            "job_id": screening_session.job_id,
            "job_title": (
                job.job_title if job else "Not analyzed"
            ),
            "total_resumes": total_resumes,
            "analyzed_resumes": analyzed_count,
            "analysis_date": history_date,
            "status": status
        })

    return results


# ==================================================
# RESUME DOWNLOAD
# ==================================================

@app.get("/api/download-resume/{resume_id}")
def download_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get resume IDs belonging to the logged-in user
    owned_resume_ids = get_user_resume_ids(current_user, db)

    # Verify that this resume belongs to the user's screening sessions
    if resume_id not in owned_resume_ids:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    resume = db.query(Resume).filter(
        Resume.resume_id == resume_id
    ).first()

    if resume is None:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    file_path = UPLOAD_DIR / resume.stored_filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Resume file not found."
        )

    return FileResponse(
        path=file_path,
        filename=resume.original_filename
    )


# ==================================================
# DELETE SINGLE RESUME
# ==================================================

@app.delete("/api/resumes/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Verify that the resume is linked to this user's sessions
        owned_resume_ids = get_user_resume_ids(current_user, db)

        if resume_id not in owned_resume_ids:
            raise HTTPException(
                status_code=404,
                detail="Resume not found."
            )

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

        # Remove only this user's screening-session links
        user_session_ids = [
            row[0]
            for row in db.query(
                ScreeningSession.session_id
            ).filter(
                ScreeningSession.user_id == current_user.user_id
            ).all()
        ]

        db.query(ScreeningSessionResume).filter(
            ScreeningSessionResume.session_id.in_(user_session_ids),
            ScreeningSessionResume.resume_id == resume_id
        ).delete(synchronize_session=False)

        # Keep the resume if another account still references it
        remaining_link = db.query(
            ScreeningSessionResume
        ).filter(
            ScreeningSessionResume.resume_id == resume_id
        ).first()

        if remaining_link is None:
            db.query(ResumeAnalysis).filter(
                ResumeAnalysis.resume_id == resume_id
            ).delete(synchronize_session=False)

            db.delete(resume)
            db.flush()

            # Remove candidate only if no resumes remain
            remaining_resume = db.query(Resume).filter(
                Resume.candidate_id == candidate_id
            ).first()

            if remaining_resume is None:
                candidate = db.query(Candidate).filter(
                    Candidate.candidate_id == candidate_id
                ).first()

                if candidate:
                    db.delete(candidate)

        db.commit()

        # Delete physical file only when its database record is deleted
        if remaining_link is None and stored_filename:
            file_path = UPLOAD_DIR / Path(stored_filename).name

            try:
                if file_path.is_file():
                    file_path.unlink()
            except OSError as file_error:
                print(f"Resume file cleanup error: {file_error}")

        return {
            "message": "Resume removed from your account successfully.",
            "resume_id": resume_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()
        print(f"Resume deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete resume."
        )


# ==================================================
# DELETE ALL RESUMES
# ==================================================

@app.delete("/api/resumes/all")
def delete_all_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # Get only this user's screening sessions
        user_session_ids = [
            row[0]
            for row in db.query(
                ScreeningSession.session_id
            ).filter(
                ScreeningSession.user_id == current_user.user_id
            ).all()
        ]

        if not user_session_ids:
            return {
                "message": "No resumes found in your account.",
                "deleted_resumes": 0,
                "deleted_candidates": 0,
                "deleted_files": 0
            }

        # Get only resumes linked to this user's sessions
        user_resume_ids = [
            row[0]
            for row in db.query(
                ScreeningSessionResume.resume_id
            ).filter(
                ScreeningSessionResume.session_id.in_(user_session_ids)
            ).distinct().all()
        ]

        deleted_files = []
        deleted_resume_count = 0
        deleted_candidate_ids = set()

        # Remove only this user's screening-session links
        db.query(ScreeningSessionResume).filter(
            ScreeningSessionResume.session_id.in_(user_session_ids)
        ).delete(synchronize_session=False)

        # Delete resume records only when no other user references them
        for resume_id in user_resume_ids:
            remaining_link = db.query(
                ScreeningSessionResume
            ).filter(
                ScreeningSessionResume.resume_id == resume_id
            ).first()

            if remaining_link is None:
                resume = db.query(Resume).filter(
                    Resume.resume_id == resume_id
                ).first()

                if resume:
                    deleted_files.append(resume.stored_filename)
                    deleted_candidate_ids.add(resume.candidate_id)

                    db.query(ResumeAnalysis).filter(
                        ResumeAnalysis.resume_id == resume_id
                    ).delete(synchronize_session=False)

                    db.delete(resume)
                    deleted_resume_count += 1

        db.flush()

        # Delete candidates only if they have no remaining resumes
        deleted_candidate_count = 0

        for candidate_id in deleted_candidate_ids:
            remaining_resume = db.query(Resume).filter(
                Resume.candidate_id == candidate_id
            ).first()

            if remaining_resume is None:
                candidate = db.query(Candidate).filter(
                    Candidate.candidate_id == candidate_id
                ).first()

                if candidate:
                    db.delete(candidate)
                    deleted_candidate_count += 1

        db.commit()

        # Delete physical files after the database commit
        deleted_file_count = 0

        for stored_filename in deleted_files:
            if not stored_filename:
                continue

            file_path = UPLOAD_DIR / Path(stored_filename).name

            try:
                if file_path.is_file():
                    file_path.unlink()
                    deleted_file_count += 1
            except OSError as file_error:
                print(f"Resume file cleanup error: {file_error}")

        return {
            "message": "Your resumes were deleted successfully.",
            "deleted_resumes": deleted_resume_count,
            "deleted_candidates": deleted_candidate_count,
            "deleted_files": deleted_file_count
        }

    except Exception as error:
        db.rollback()
        print(f"Delete all resumes error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete your resumes."
        )


# ==================================================
# JOB MANAGEMENT
# ==================================================

def get_owned_job(
    job_id: int,
    current_user: User,
    db: Session
):
    job = db.query(Job).join(
        ScreeningSession,
        ScreeningSession.job_id == Job.job_id
    ).filter(
        Job.job_id == job_id,
        ScreeningSession.user_id == current_user.user_id
    ).first()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found."
        )

    # Do not allow changes to a job shared with another account.
    other_user_reference = db.query(ScreeningSession).filter(
        ScreeningSession.job_id == job_id,
        ScreeningSession.user_id != current_user.user_id
    ).first()

    if other_user_reference:
        raise HTTPException(
            status_code=409,
            detail="This job is shared with another account and cannot be modified."
        )

    return job


@app.post("/api/jobs")
def create_job(
    job_data: JobPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = get_owned_screening_session(
        job_data.session_id,
        current_user,
        db
    )

    if session.job_id is not None:
        raise HTTPException(
            status_code=409,
            detail="This screening session already has a job."
        )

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
        db.flush()

        session.job_id = job.job_id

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


@app.get("/api/jobs")
def get_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    jobs = db.query(Job).join(
        ScreeningSession,
        ScreeningSession.job_id == Job.job_id
    ).filter(
        ScreeningSession.user_id == current_user.user_id
    ).distinct().order_by(
        Job.created_at.desc()
    ).all()

    return [
        {
            "job_id": job.job_id,
            "job_title": job.job_title,
            "job_description": job.job_description,
            "created_at": job.created_at
        }
        for job in jobs
        if not db.query(ScreeningSession).filter(
            ScreeningSession.job_id == job.job_id,
            ScreeningSession.user_id != current_user.user_id
        ).first()
    ]


@app.put("/api/jobs/{job_id}")
def update_job(
    job_id: int,
    job_data: JobPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    job = get_owned_job(job_id, current_user, db)

    session = get_owned_screening_session(
        job_data.session_id,
        current_user,
        db
    )

    if session.job_id != job.job_id:
        raise HTTPException(
            status_code=400,
            detail="The job does not belong to the supplied screening session."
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


@app.delete("/api/jobs/{job_id}")
def delete_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    job = get_owned_job(job_id, current_user, db)

    try:
        deleted_analyses = db.query(
            ResumeAnalysis
        ).filter(
            ResumeAnalysis.job_id == job_id
        ).delete(synchronize_session=False)

        db.query(ScreeningSession).filter(
            ScreeningSession.job_id == job_id,
            ScreeningSession.user_id == current_user.user_id
        ).update(
            {ScreeningSession.job_id: None},
            synchronize_session=False
        )

        db.delete(job)
        db.commit()

        return {
            "message": "Job and its related analysis records deleted successfully.",
            "job_id": job_id,
            "deleted_analysis_records": deleted_analyses
        }

    except Exception as error:
        db.rollback()
        print(f"Job deletion error: {error}")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while deleting the job."
        )


# ==================================================
# SCREENING SESSION MANAGEMENT
# ==================================================

@app.post("/api/screening-sessions", status_code=201)
def create_screening_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = ScreeningSession(
        session_id=str(uuid.uuid4()),
        user_id=current_user.user_id
    )

    try:
        db.add(session)
        db.commit()
        db.refresh(session)

        return {
            "message": "Screening session created successfully.",
            "session_id": session.session_id,
            "created_at": session.created_at
        }

    except Exception as error:
        db.rollback()
        print(f"Screening session creation error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to create a screening session."
        )


# ==================================================
# USER RESUME OWNERSHIP HELPER
# ==================================================

def get_user_resume_ids(
    current_user: User,
    db: Session
):
    return [
        row[0]
        for row in db.query(
            ScreeningSessionResume.resume_id
        ).join(
            ScreeningSession,
            ScreeningSession.session_id ==
            ScreeningSessionResume.session_id
        ).filter(
            ScreeningSession.user_id == current_user.user_id
        ).distinct().all()
    ]


# ==================================================
# SCREENING SESSION OWNERSHIP HELPER
# ==================================================

def get_owned_screening_session(
    session_id: str,
    current_user: User,
    db: Session
):
    session = db.query(ScreeningSession).filter(
        ScreeningSession.session_id == session_id,
        ScreeningSession.user_id == current_user.user_id
    ).first()

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Screening session not found."
        )

    return session


# ==================================================
# RESUME UPLOAD
# ==================================================



@app.post("/api/upload-resumes")
async def upload_resumes(
    session_id: str = Form(...),
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    uploaded_files = []
    saved_paths = []
    skipped_files = []

    try:
        get_owned_screening_session(
            session_id,
            current_user,
            db
        )

        # Validate all files before processing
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
            file_content = await file.read()

            if not file_content:
                skipped_files.append({
                    "filename": file.filename,
                    "status": "skipped",
                    "message": "The uploaded file is empty."
                })
                continue

            content_hash = hashlib.sha256(
                file_content
            ).hexdigest()

            # Check whether this resume is already linked
            # to the current screening session
            existing_mapping = db.query(
                ScreeningSessionResume
            ).filter(
                ScreeningSessionResume.session_id == session_id,
                ScreeningSessionResume.content_hash == content_hash
            ).first()

            if existing_mapping is not None:
                skipped_files.append({
                    "filename": file.filename,
                    "status": "duplicate",
                    "message": (
                        "This resume is already present "
                        "in this screening session."
                    )
                })
                continue

            # Search for an existing resume belonging
            # ONLY to the currently logged-in recruiter
            resume = db.query(Resume).join(
                ScreeningSessionResume,
                ScreeningSessionResume.resume_id == Resume.resume_id
            ).join(
                ScreeningSession,
                ScreeningSession.session_id ==
                ScreeningSessionResume.session_id
            ).filter(
                Resume.content_hash == content_hash,
                ScreeningSession.user_id == current_user.user_id
            ).first()

            if resume is not None:

                # Reuse the existing candidate belonging
                # to the current recruiter's account
                candidate = db.query(Candidate).filter(
                    Candidate.candidate_id == resume.candidate_id
                ).first()

                if candidate is None:
                    raise HTTPException(
                        status_code=500,
                        detail=(
                            "Candidate record for the existing "
                            "resume was not found."
                        )
                    )

                candidate_info = {
                    "candidate_name": candidate.full_name,
                    "email": candidate.email,
                    "phone": candidate.phone
                }

                reused_existing = True

            else:
                # Create a separate resume for this recruiter
                saved_filename = (
                    f"{uuid.uuid4().hex}{extension}"
                )

                file_path = UPLOAD_DIR / saved_filename

                with file_path.open("wb") as buffer:
                    buffer.write(file_content)

                saved_paths.append(file_path)

                # Extract resume information
                extracted_text = extract_resume_text(file_path)

                candidate_info = extract_candidate_information(
                    extracted_text
                )

                # Create a new candidate
                candidate = Candidate(
                    full_name=candidate_info.get("candidate_name"),
                    email=candidate_info.get("email"),
                    phone=candidate_info.get("phone")
                )

                db.add(candidate)
                db.flush()

                # Create a new resume
                resume = Resume(
                    candidate_id=candidate.candidate_id,
                    original_filename=file.filename,
                    stored_filename=saved_filename,
                    file_type=extension.replace(".", ""),
                    content_hash=content_hash
                )

                db.add(resume)
                db.flush()

                reused_existing = False

            # Link the resume to the current screening session
            mapping = ScreeningSessionResume(
                session_id=session_id,
                resume_id=resume.resume_id,
                content_hash=content_hash
            )

            db.add(mapping)
            db.flush()

            uploaded_files.append({
                "file_id": resume.stored_filename,
                "resume_id": resume.resume_id,
                "candidate_id": resume.candidate_id,
                "original_filename": file.filename,
                "status": "uploaded",
                "reused_existing": reused_existing,
                "candidate_information": candidate_info
            })

        db.commit()

        return {
            "message": "Resume upload process completed.",
            "session_id": session_id,
            "total_files": len(uploaded_files),
            "files": uploaded_files,
            "skipped_files": skipped_files,
            "total_skipped": len(skipped_files)
        }

    except Exception as error:
        db.rollback()

        for file_path in saved_paths:
            try:
                if file_path.exists():
                    file_path.unlink()
            except OSError as cleanup_error:
                print(
                    f"Upload cleanup error: {cleanup_error}"
                )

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
    session_id: str = Form(...),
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

    screening_session = get_owned_screening_session(
        session_id,
        current_user,
        db
    )

    # Reuse the existing job for subsequent batches.
    existing_job = None

    if screening_session.job_id is not None:
        existing_job = db.query(Job).filter(
            Job.job_id == screening_session.job_id
        ).first()

        if existing_job is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The job linked to this screening session could not "
                    "be found. Please create a new screening session."
                )
            )

        if (
            existing_job.job_description.strip()
            != job_description.strip()
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "This screening session is already linked to a job "
                    "description. Start a new screening session to screen "
                    "resumes for a different job."
                )
            )

        requested_title = (
            job_title.strip()
            if job_title and job_title.strip()
            else "Untitled Job"
        )

        if existing_job.job_title != requested_title:
            raise HTTPException(
                status_code=409,
                detail=(
                    "The job title for this screening session cannot be "
                    "changed. Start a new screening session for a different job."
                )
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

        mapping = db.query(
            ScreeningSessionResume
        ).join(
            Resume,
            ScreeningSessionResume.resume_id == Resume.resume_id
        ).filter(
            ScreeningSessionResume.session_id == session_id,
            ScreeningSessionResume.resume_id == Resume.resume_id,
            Resume.stored_filename == file_id
        ).first()

        if mapping is None:
            raise HTTPException(
                status_code=403,
                detail=(
                    "A selected resume does not belong "
                    "to this screening session."
                )
            )

        # Skip resumes already analysed for this session's job.
        if screening_session.job_id is not None:
            prior_analysis = db.query(ResumeAnalysis).filter(
                ResumeAnalysis.resume_id == mapping.resume_id,
                ResumeAnalysis.job_id == screening_session.job_id
            ).first()

            if prior_analysis is not None:
                continue

        resume = db.query(Resume).filter(
            Resume.resume_id == mapping.resume_id
        ).first()

        file_path = UPLOAD_DIR / file_id

        if resume is None or not file_path.is_file():
            raise HTTPException(
                status_code=404,
                detail=f"Uploaded resume file not found: {file_id}"
            )

        selected_resumes.append(
            (resume, file_path)
        )

    if not selected_resumes:
        raise HTTPException(
            status_code=409,
            detail=(
                "There are no new resumes to analyse. The selected resumes "
                "may already have been analysed in this screening session."
            )
        )

    results = []

    try:
        if existing_job is not None:
            job = existing_job
        else:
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

            screening_session.job_id = job.job_id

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
                matched_skills=match_result["matched_skills"],
                missing_skills=match_result["missing_skills"]
            )

            db.add(analysis)

            results.append({
                "file_id": resume.stored_filename,
                "original_filename": resume.original_filename,
                "candidate_name": candidate.full_name,
                "email": candidate.email,
                "overall_match_percentage": (
                    match_result["overall_match_percentage"]
                ),
                "skill_match_percentage": (
                    match_result["skill_match_percentage"]
                ),
                "text_similarity_percentage": (
                    match_result["text_similarity_percentage"]
                ),
                "matched_skills": match_result["matched_skills"],
                "missing_skills": match_result["missing_skills"],
                "required_skills": match_result["required_skills"]
            })

        db.commit()

        results.sort(
            key=lambda candidate: candidate[
                "overall_match_percentage"
            ],
            reverse=True
        )

        return {
            "message": (
                "Resume batch analysis completed and saved "
                "to this screening session."
            ),
            "session_id": session_id,
            "job_id": job.job_id,
            "total_candidates": len(results),
            "results": results
        }

    except Exception as error:
        db.rollback()

        print(f"Analysis error: {error}")

        if isinstance(error, HTTPException):
            raise error

        raise HTTPException(
            status_code=500,
            detail="An error occurred while analyzing resumes."
        )