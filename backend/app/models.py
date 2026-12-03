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
    UniqueConstraint,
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

    screening_sessions = relationship(
        "ScreeningSession",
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

    # Hash is not globally unique.
    # Duplicate checking is session-specific.
    content_hash = Column(
        String(64),
        nullable=True,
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

    screening_sessions = relationship(
        "ScreeningSessionResume",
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

    screening_sessions = relationship(
        "ScreeningSession",
        back_populates="user"
    )


# 6. Screening sessions table
class ScreeningSession(Base):

    __tablename__ = "screening_sessions"

    session_id = Column(
        String(36),
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    job_id = Column(
        Integer,
        ForeignKey("jobs.job_id"),
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    user = relationship(
        "User",
        back_populates="screening_sessions"
    )

    job = relationship(
        "Job",
        back_populates="screening_sessions"
    )

    resumes = relationship(
        "ScreeningSessionResume",
        back_populates="screening_session",
        cascade="all, delete-orphan"
    )


# 7. Screening session resume mapping table
class ScreeningSessionResume(Base):

    __tablename__ = "screening_session_resumes"

    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "content_hash",
            name="uq_session_resume_content_hash"
        ),
        UniqueConstraint(
            "session_id",
            "resume_id",
            name="uq_session_resume"
        )
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    session_id = Column(
        String(36),
        ForeignKey("screening_sessions.session_id"),
        nullable=False,
        index=True
    )

    resume_id = Column(
        Integer,
        ForeignKey("resumes.resume_id"),
        nullable=False
    )

    content_hash = Column(
        String(64),
        nullable=False
    )

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )

    screening_session = relationship(
        "ScreeningSession",
        back_populates="resumes"
    )

    resume = relationship(
        "Resume",
        back_populates="screening_sessions"
    )