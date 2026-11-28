
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    CheckConstraint,
    Boolean,
    text
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from .database import Base


# 1. Jobs table
class Job(Base):

    __tablename__ = "jobs"

    job_id = Column(Integer, primary_key=True, index=True)
    job_title = Column(String(150), nullable=False)
    job_description = Column(Text, nullable=False)

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    analyses = relationship(
        "ResumeAnalysis",
        back_populates="job"
    )


# 2. Candidates table
class Candidate(Base):

    __tablename__ = "candidates"

    candidate_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    full_name = Column(String(150))
    email = Column(String(255))
    phone = Column(String(30))

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    resumes = relationship(
        "Resume",
        back_populates="candidate"
    )


# 3. Resumes table
class Resume(Base):

    __tablename__ = "resumes"

    resume_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    candidate_id = Column(
        Integer,
        ForeignKey("candidates.candidate_id")
    )

    original_filename = Column(
        String(255),
        nullable=False
    )

    stored_filename = Column(
        String(255),
        nullable=False
    )

    file_type = Column(String(20))
    content_hash = Column(
        String(64),
        nullable=True,
        unique=True,
        index=True
    )

    uploaded_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    candidate = relationship(
        "Candidate",
        back_populates="resumes"
    )

    analyses = relationship(
        "ResumeAnalysis",
        back_populates="resume"
    )


# 4. Resume analysis table
class ResumeAnalysis(Base):

    __tablename__ = "resume_analysis"

    __table_args__ = (
        CheckConstraint(
            "skill_match_percentage BETWEEN 0 AND 100"
        ),
        CheckConstraint(
            "text_similarity_percentage BETWEEN 0 AND 100"
        ),
        CheckConstraint(
            "overall_match_percentage BETWEEN 0 AND 100"
        )
    )

    analysis_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    resume_id = Column(
        Integer,
        ForeignKey("resumes.resume_id"),
        nullable=False
    )

    job_id = Column(
        Integer,
        ForeignKey("jobs.job_id"),
        nullable=False
    )

    skill_match_percentage = Column(Numeric(5, 2))

    text_similarity_percentage = Column(Numeric(5, 2))

    overall_match_percentage = Column(Numeric(5, 2))

    matched_skills = Column(
        JSONB,
        server_default=text("'[]'::jsonb")
    )

    missing_skills = Column(
        JSONB,
        server_default=text("'[]'::jsonb")
    )

    analyzed_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    resume = relationship(
        "Resume",
        back_populates="analyses"
    )

    job = relationship(
        "Job",
        back_populates="analyses"
    )


# 5. Users table
class User(Base):

    __tablename__ = "users"

    user_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    full_name = Column(
        String(150),
        nullable=False
    )

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(
        String(255),
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )
